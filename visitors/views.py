import csv
import io
import posixpath
import re
import zipfile
from xml.etree import ElementTree
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST

from accounts.access import role_for_user
from accounts.decorators import role_required
from accounts.models import UserProfile
from .forms import VisitorForm
from .models import Visitor, VisitorActivity


User = get_user_model()


def _read_import_rows(upload, suffix):
    if suffix == 'csv':
        return list(csv.reader(io.TextIOWrapper(upload.file, encoding='utf-8-sig', newline='')))
    if suffix != 'xlsx':
        raise ValueError('Upload a CSV or Excel (.xlsx) file.')

    with zipfile.ZipFile(upload) as workbook:
        ns = {'main': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
              'rel': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
              'pkg': 'http://schemas.openxmlformats.org/package/2006/relationships'}
        workbook_xml = ElementTree.fromstring(workbook.read('xl/workbook.xml'))
        sheet = workbook_xml.find('main:sheets/main:sheet', ns)
        if sheet is None:
            raise ValueError('The workbook does not contain a worksheet.')
        rel_id = sheet.attrib.get('{%s}id' % ns['rel'])
        rels = ElementTree.fromstring(workbook.read('xl/_rels/workbook.xml.rels'))
        target = next((item.attrib['Target'] for item in rels.findall('pkg:Relationship', ns)
                       if item.attrib.get('Id') == rel_id), None)
        if not target:
            raise ValueError('The workbook worksheet could not be found.')
        sheet_path = posixpath.normpath(posixpath.join('xl', target.lstrip('/')) if not target.startswith('/') else target.lstrip('/'))
        worksheet = ElementTree.fromstring(workbook.read(sheet_path))
        strings = []
        if 'xl/sharedStrings.xml' in workbook.namelist():
            shared = ElementTree.fromstring(workbook.read('xl/sharedStrings.xml'))
            strings = [''.join(node.itertext()) for node in shared.findall('main:si', ns)]

        rows = []
        for row_node in worksheet.findall('.//main:sheetData/main:row', ns):
            values = []
            for cell in row_node.findall('main:c', ns):
                ref = cell.attrib.get('r', '')
                letters = ''.join(char for char in ref if char.isalpha())
                column = 0
                for char in letters.upper():
                    column = column * 26 + ord(char) - ord('A') + 1
                while len(values) < column:
                    values.append(None)
                cell_type = cell.attrib.get('t')
                value_node = cell.find('main:v', ns)
                value = value_node.text if value_node is not None else None
                if cell_type == 's' and value is not None:
                    value = strings[int(value)]
                elif cell_type == 'inlineStr':
                    value = ''.join(cell.find('main:is', ns).itertext()) if cell.find('main:is', ns) is not None else ''
                values[column - 1] = value
            rows.append(values)
        return rows


def _import_status(value):
    label = re.sub(r'[^a-z]+', ' ', str(value or '').strip().lower()).strip()
    aliases = {
        '': 'EXPECTED', 'expected': 'EXPECTED',
        'inside': 'CHECKED_IN', 'checked in': 'CHECKED_IN', 'checkedin': 'CHECKED_IN',
        'checked out': 'CHECKED_OUT', 'checkedout': 'CHECKED_OUT',
        'cancelled': 'CANCELLED', 'canceled': 'CANCELLED',
    }
    return aliases.get(label, str(value or '').strip().upper().replace(' ', '_'))


def _import_datetime(value):
    if value is None or not str(value).strip():
        return None
    raw = str(value).strip()
    parsed = parse_datetime(raw)
    if parsed is None:
        for date_format in (
            '%d %b %Y, %H:%M', '%d %b %Y, %H:%M:%S',
            '%Y-%m-%d %H:%M', '%Y-%m-%d %H:%M:%S',
            '%d/%m/%Y %H:%M', '%m/%d/%Y %H:%M',
            '%d %b %Y', '%Y-%m-%d',
        ):
            try:
                parsed = datetime.strptime(raw, date_format)
                break
            except ValueError:
                continue
    if parsed is None:
        try:
            serial = float(raw)
            parsed = datetime(1899, 12, 30) + timedelta(days=serial)
        except (ValueError, OverflowError):
            raise ValueError(f'Invalid date/time value: {raw}')
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _prepare_import_row(data):
    check_in_value = data.get('check_in_at') or ' '.join(
        part for part in (data.get('check_in_date', ''), data.get('check_in_time', '')) if part
    )
    check_out_value = data.get('check_out_at') or ' '.join(
        part for part in (data.get('check_out_date', ''), data.get('check_out_time', '')) if part
    )
    check_in_at = _import_datetime(check_in_value)
    check_out_at = _import_datetime(check_out_value)
    if check_in_at and check_out_at and check_out_at < check_in_at:
        raise ValueError('Checked out date/time must be after checked in date/time.')
    raw_status = data.get('status', '').strip()
    if raw_status:
        data['status'] = _import_status(raw_status)
    elif check_out_at:
        data['status'] = 'CHECKED_OUT'
    elif check_in_at:
        data['status'] = 'CHECKED_IN'
    else:
        data['status'] = 'EXPECTED'
    return VisitorForm(data), check_in_at, check_out_at


def _import_headers(row):
    aliases = {
        'name': 'full_name', 'visitor_name': 'full_name',
        'person_to_meet': 'host', 'host_name': 'host',
        'organization': 'company', 'organisation': 'company',
        'visitor_status': 'status', 'checked_in': 'check_in_at',
        'checked_in_at': 'check_in_at', 'check_in': 'check_in_at',
        'checkin': 'check_in_at', 'checkin_time': 'check_in_time',
        'checked_in_time': 'check_in_time', 'check_in_time': 'check_in_time',
        'checkin_date': 'check_in_date', 'checked_in_date': 'check_in_date',
        'check_in_date': 'check_in_date',
        'checked_in_date_time': 'check_in_at', 'check_in_date_time': 'check_in_at',
        'checked_out': 'check_out_at', 'checked_out_at': 'check_out_at',
        'check_out': 'check_out_at', 'checkout': 'check_out_at',
        'checkout_time': 'check_out_time', 'checked_out_time': 'check_out_time',
        'check_out_time': 'check_out_time', 'checkout_date': 'check_out_date',
        'checked_out_date': 'check_out_date', 'check_out_date': 'check_out_date',
        'checked_out_date_time': 'check_out_at',
        'check_out_date_time': 'check_out_at',
    }
    normalized = []
    for cell in row:
        header = re.sub(r'[^a-z0-9]+', '_', str(cell or '').strip().lower()).strip('_')
        normalized.append(aliases.get(header, header))
    return normalized


def _filtered_visitors(request):
    qs = Visitor.objects.select_related('created_by').all()
    if request.GET.get('clear') == '1':
        request.session.pop('visitor_filters', None)
    elif 'q' in request.GET or 'status' in request.GET:
        request.session['visitor_filters'] = {
            'q': request.GET.get('q', '').strip(),
            'status': request.GET.get('status', '').strip(),
        }
    filters = request.session.get('visitor_filters', {})
    query = filters.get('q', '').strip()
    status = filters.get('status', '').strip()
    if query:
        qs = qs.filter(
            Q(full_name__icontains=query) | Q(email__icontains=query) |
            Q(company__icontains=query) | Q(purpose__icontains=query) |
            Q(host__icontains=query)
        )
    if status in dict(Visitor.STATUSES):
        qs = qs.filter(status=status)
    return qs, query, status


def _record_activity(visitor, actor, action, details=''):
    VisitorActivity.objects.create(visitor=visitor, actor=actor, action=action, details=details)


def _visitor_report_data(visitor):
    return {
        'full_name': visitor.full_name,
        'email': visitor.email,
        'phone': visitor.phone,
        'company': visitor.company,
        'purpose': visitor.purpose,
        'host': visitor.host,
        'status': visitor.status,
        'created_at': visitor.created_at.isoformat(),
        'check_in_at': visitor.check_in_at.isoformat() if visitor.check_in_at else '',
        'check_out_at': visitor.check_out_at.isoformat() if visitor.check_out_at else '',
    }


def _safe_csv_value(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def home(request):
    return redirect('dashboard') if request.user.is_authenticated else render(request, 'home.html')


def about(request):
    return render(request, 'about.html')


@login_required
def dashboard(request):
    role = role_for_user(request.user)
    if role == UserProfile.ADMIN:
        return redirect('visitor_analytics')
    if role == UserProfile.RECEPTIONIST:
        return redirect('receptionist_dashboard')
    from django.http import HttpResponseForbidden
    return HttpResponseForbidden('This account has no active application role.')


@role_required(UserProfile.ADMIN)
def admin_dashboard(request):
    # Keep old bookmarks working without retaining a separate Admin overview page.
    return redirect('visitor_analytics')


@role_required(UserProfile.ADMIN)
def visitor_analytics(request):
    today = timezone.localdate()
    period = request.GET.get('period', '30')
    days = int(period) if period in {'7', '30', '90'} else 30
    start = today - timedelta(days=days - 1)
    daily = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        daily.append({'day': day.strftime('%d %b'), 'count': Visitor.objects.filter(created_at__date=day).count()})
    peak = max((item['count'] for item in daily), default=0)
    for item in daily:
        item['height'] = max(4, round(item['count'] * 100 / peak)) if peak else 4
    hours = []
    for hour in range(24):
        hours.append({'hour': f'{hour:02d}:00', 'count': Visitor.objects.filter(check_in_at__hour=hour).count()})
    peak_hour = max(hours, key=lambda item: item['count']) if any(item['count'] for item in hours) else None
    context = {
        'period': str(days), 'daily': daily,
        'weekly_count': Visitor.objects.filter(created_at__date__gte=today - timedelta(days=6)).count(),
        'monthly_count': Visitor.objects.filter(created_at__date__gte=today - timedelta(days=29)).count(),
        'checkin_count': Visitor.objects.filter(check_in_at__isnull=False).count(),
        'checkout_count': Visitor.objects.filter(check_out_at__isnull=False).count(),
        'companies': Visitor.objects.exclude(company='').values('company').annotate(total=Count('id')).order_by('-total', 'company')[:8],
        'receptionist_totals': User.objects.filter(profile__role=UserProfile.RECEPTIONIST).annotate(total=Count('registered_visitors')).order_by('-total', 'username')[:10],
        'hours': hours,
        'peak_hour': peak_hour,
        'recent_visitors': Visitor.objects.select_related('created_by')[:10],
        'recent_activity': VisitorActivity.objects.select_related('actor', 'visitor')[:10],
    }
    return render(request, 'visitors/visitor_analytics.html', context)


@role_required(UserProfile.RECEPTIONIST)
def receptionist_dashboard(request):
    today = timezone.localdate()
    visitors = Visitor.objects.all()
    context = {
        'today_count': visitors.filter(created_at__date=today).count(),
        'active_count': visitors.filter(status='CHECKED_IN').count(),
        'completed_count': visitors.filter(status='CHECKED_OUT', check_out_at__date=today).count(),
        'recent_visitors': visitors.select_related('created_by')[:8],
    }
    return render(request, 'visitors/receptionist_dashboard.html', context)


@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def visitor_list(request):
    qs, query, status = _filtered_visitors(request)
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'visitors/visitor_list.html', {
        'visitors': page,
        'page_obj': page,
        'query': query,
        'selected_status': status,
        'can_edit_visitors': True,
        'is_admin': role_for_user(request.user) == UserProfile.ADMIN,
    })


@role_required(UserProfile.ADMIN)
def visitor_export(request, file_format):
    if file_format not in ('csv', 'json'):
        return HttpResponseBadRequest('Unsupported report format.')
    qs, _, _ = _filtered_visitors(request)
    fields = ['full_name', 'email', 'phone', 'company', 'purpose', 'host', 'status', 'created_at', 'check_in_at', 'check_out_at']
    if file_format == 'json':
        response = JsonResponse([_visitor_report_data(visitor) for visitor in qs], safe=False, json_dumps_params={'ensure_ascii': False})
    else:
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(fields)
        for visitor in qs.iterator():
            writer.writerow([_safe_csv_value(value) for value in _visitor_report_data(visitor).values()])
    response['Content-Disposition'] = f'attachment; filename="visitors.{file_format}"'
    response['Cache-Control'] = 'private, no-store'
    return response


@role_required(UserProfile.ADMIN)
def reports(request):
    return render(request, 'visitors/reports.html', {
        'total_count': Visitor.objects.count(),
        'inside_count': Visitor.objects.filter(status='CHECKED_IN').count(),
        'today_count': Visitor.objects.filter(created_at__date=timezone.localdate()).count(),
    })


@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def visitor_create(request):
    form = VisitorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        visitor = form.save(commit=False)
        requested_status = visitor.status
        visitor.status = 'EXPECTED'
        visitor.created_by = request.user
        visitor.save()
        _record_activity(visitor, request.user, 'REGISTERED')
        if requested_status != 'EXPECTED':
            visitor.set_status(requested_status)
            action = {'CHECKED_IN': 'CHECKED_IN', 'CHECKED_OUT': 'CHECKED_OUT'}.get(requested_status, 'UPDATED')
            _record_activity(visitor, request.user, action, f'Status set to {visitor.get_status_display()} during registration')
        messages.success(request, 'Visitor registered successfully.')
        return redirect('visitor_list')
    return render(request, 'visitors/visitor_form.html', {'form': form, 'page_title': 'Register a visitor', 'button_text': 'Save visitor'})


@role_required(UserProfile.RECEPTIONIST)
def visitor_import(request):
    imported_count = 0
    row_errors = []
    if request.method == 'POST':
        upload = request.FILES.get('file')
        if not upload:
            row_errors.append('Choose a CSV or Excel (.xlsx) file to upload.')
        elif upload.size > 5 * 1024 * 1024:
            row_errors.append('The file is too large. Maximum size is 5 MB.')
        else:
            suffix = upload.name.rsplit('.', 1)[-1].lower() if '.' in upload.name else ''
            try:
                rows = _read_import_rows(upload, suffix)

                if not rows:
                    raise ValueError('The file is empty.')
                headers = _import_headers(rows[0])
                required = {'full_name', 'email', 'phone', 'purpose', 'host'}
                missing = sorted(required - set(headers))
                if missing:
                    raise ValueError('Missing required columns: ' + ', '.join(missing))
                if len(rows) - 1 > 1000:
                    raise ValueError('The file has more than 1,000 data rows. Split it into smaller files.')

                valid_visitors = []
                for row_number, row in enumerate(rows[1:], start=2):
                    if not any(cell is not None and str(cell).strip() for cell in row):
                        continue
                    data = {header: ('' if value is None else str(value).strip())
                            for header, value in zip(headers, row) if header}
                    try:
                        form, check_in_at, check_out_at = _prepare_import_row(data)
                    except ValueError as exc:
                        row_errors.append(f'Row {row_number}: {exc}')
                        continue
                    if form.is_valid():
                        visitor = form.save(commit=False)
                        visitor.check_in_at = check_in_at
                        visitor.check_out_at = check_out_at
                        visitor.created_by = request.user
                        valid_visitors.append(visitor)
                    else:
                        details = '; '.join(f'{field}: {", ".join(errors)}' for field, errors in form.errors.items())
                        row_errors.append(f'Row {row_number}: {details}')

                if not valid_visitors and not row_errors:
                    row_errors.append('No visitor records were found in the file.')
                if valid_visitors:
                    imported_at = timezone.now()
                    for visitor in valid_visitors:
                        if visitor.status == 'CHECKED_IN':
                            visitor.check_in_at = visitor.check_in_at or imported_at
                        elif visitor.status == 'CHECKED_OUT':
                            visitor.check_out_at = visitor.check_out_at or imported_at
                    with transaction.atomic():
                        Visitor.objects.bulk_create(valid_visitors)
                        VisitorActivity.objects.bulk_create([
                            VisitorActivity(visitor=visitor, actor=request.user, action='REGISTERED', details='Imported from file')
                            for visitor in valid_visitors
                        ])
                    imported_count = len(valid_visitors)
            except (ValueError, UnicodeDecodeError, csv.Error, zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
                row_errors.append(str(exc))
            except Exception as exc:
                # Keep malformed workbooks and unreadable uploads from becoming server errors.
                from django.core.exceptions import ValidationError
                if isinstance(exc, ValidationError):
                    row_errors.append(str(exc))
                else:
                    row_errors.append('The file could not be read. Check that it is a valid CSV or .xlsx file.')
        if imported_count:
            messages.success(request, f'{imported_count} visitor record(s) imported successfully.')
    return render(request, 'visitors/visitor_import.html', {
        'imported_count': imported_count,
        'row_errors': row_errors,
    })


@require_POST
@role_required(UserProfile.RECEPTIONIST)
def visitor_import_preview(request):
    upload = request.FILES.get('file')
    if not upload:
        return JsonResponse({'error': 'Choose a file to preview.'}, status=400)
    if upload.size > 5 * 1024 * 1024:
        return JsonResponse({'error': 'The maximum file size is 5 MB.'}, status=400)
    suffix = upload.name.rsplit('.', 1)[-1].lower() if '.' in upload.name else ''
    try:
        rows = _read_import_rows(upload, suffix)
        if not rows:
            return JsonResponse({'error': 'The file is empty.'}, status=400)
        headers = _import_headers(rows[0])
        missing = sorted({'full_name', 'email', 'phone', 'purpose', 'host'} - set(headers))
        if missing:
            return JsonResponse({'error': 'Missing required columns: ' + ', '.join(missing)}, status=400)
        if len(rows) - 1 > 1000:
            return JsonResponse({'error': 'The file has more than 1,000 data rows.'}, status=400)
        valid_count = 0
        errors = []
        preview_rows = []
        total_count = 0
        for row_number, row in enumerate(rows[1:], start=2):
            if not any(cell is not None and str(cell).strip() for cell in row):
                continue
            total_count += 1
            data = {header: ('' if value is None else str(value).strip())
                    for header, value in zip(headers, row) if header}
            try:
                form, check_in_at, check_out_at = _prepare_import_row(data)
            except ValueError as exc:
                errors.append(f'Row {row_number}: {exc}')
                continue
            if form.is_valid():
                valid_count += 1
                if len(preview_rows) < 10:
                    cleaned = form.cleaned_data
                    preview_rows.append({
                        'full_name': cleaned.get('full_name', ''), 'email': cleaned.get('email', ''),
                        'phone': cleaned.get('phone', ''), 'company': cleaned.get('company', ''),
                        'purpose': cleaned.get('purpose', ''), 'host': cleaned.get('host', ''),
                        'status': dict(Visitor.STATUSES).get(cleaned.get('status'), ''),
                        'check_in_at': timezone.localtime(check_in_at).strftime('%d %b %Y, %H:%M') if check_in_at else '',
                        'check_out_at': timezone.localtime(check_out_at).strftime('%d %b %Y, %H:%M') if check_out_at else '',
                    })
            else:
                details = '; '.join(f'{field}: {", ".join(messages)}' for field, messages in form.errors.items())
                errors.append(f'Row {row_number}: {details}')
        return JsonResponse({'total_rows': total_count, 'valid_rows': valid_count,
                             'error_count': total_count - valid_count, 'errors': errors[:20],
                             'rows': preview_rows})
    except (ValueError, UnicodeDecodeError, csv.Error, OSError, zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        return JsonResponse({'error': 'The file could not be read. Check that it is a valid CSV or .xlsx file.'}, status=400)


@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def visitor_update(request, pk):
    obj = get_object_or_404(Visitor, pk=pk)
    form = VisitorForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        previous_status = obj.status
        visitor = form.save(commit=False)
        new_status = visitor.status
        visitor.status = previous_status
        visitor.save()
        if new_status != previous_status:
            visitor.set_status(new_status)
            activity_action = {'CHECKED_IN': 'CHECKED_IN', 'CHECKED_OUT': 'CHECKED_OUT'}.get(new_status, 'UPDATED')
            _record_activity(visitor, request.user, activity_action, f'Status changed to {visitor.get_status_display()}')
        else:
            _record_activity(visitor, request.user, 'UPDATED')
        messages.success(request, 'Visitor details updated.')
        return redirect('visitor_list')
    return render(request, 'visitors/visitor_form.html', {'form': form, 'page_title': 'Edit visitor', 'button_text': 'Update visitor'})


@role_required(UserProfile.ADMIN)
def visitor_delete(request, pk):
    obj = get_object_or_404(Visitor, pk=pk)
    if request.method == 'POST':
        name = obj.full_name
        _record_activity(obj, request.user, 'UPDATED', f'Visitor record deleted: {name}')
        obj.delete()
        messages.success(request, f'{name} was deleted.')
        return redirect('visitor_list')
    return render(request, 'visitors/visitor_confirm_delete.html', {'visitor': obj})


@require_POST
@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def check_in(request, pk):
    obj = get_object_or_404(Visitor, pk=pk)
    if obj.status != 'CHECKED_IN':
        obj.check_in()
        _record_activity(obj, request.user, 'CHECKED_IN')
    messages.success(request, f'{obj.full_name} checked in.')
    return redirect('visitor_list')


@require_POST
@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def check_out(request, pk):
    obj = get_object_or_404(Visitor, pk=pk)
    if obj.status != 'CHECKED_OUT':
        obj.check_out()
        _record_activity(obj, request.user, 'CHECKED_OUT')
    messages.success(request, f'{obj.full_name} checked out.')
    return redirect('visitor_list')


@require_POST
@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def visitor_change_status(request, pk):
    status = request.POST.get('status')
    if status not in dict(Visitor.STATUSES):
        return HttpResponseBadRequest('Unsupported visitor status.')
    visitor = get_object_or_404(Visitor, pk=pk)
    old_status = visitor.status
    visitor.set_status(status)
    if old_status != status:
        action = {'CHECKED_IN': 'CHECKED_IN', 'CHECKED_OUT': 'CHECKED_OUT'}.get(status, 'UPDATED')
        _record_activity(visitor, request.user, action, f'Status changed to {visitor.get_status_display()}')
    messages.success(request, f'{visitor.full_name} status updated to {visitor.get_status_display()}.')
    return redirect('visitor_list')


@role_required(UserProfile.ADMIN)
def my_activity(request):
    return redirect('activity_logs')


@role_required(UserProfile.ADMIN)
def activity_logs(request):
    activities = VisitorActivity.objects.select_related('actor', 'visitor')[:150]
    return render(request, 'visitors/activity_logs.html', {'activities': activities})
