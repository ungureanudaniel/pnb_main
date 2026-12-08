from django.shortcuts import get_object_or_404, render, redirect
from services.models import AllowedVehicles, VehicleCategory, AccessArea
from .models import Law
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
import csv
import json
import traceback
import openpyxl
from .forms import ExcelUploadForm, VehicleAccessAreaForm, VehicleForm, VehicleCategoryForm
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from datetime import date, datetime
from django.utils import timezone
from django.utils.text import slugify
#=================add vehicle category===============================
@login_required(login_url='signin')
def add_vehicle_category(request):
    """
    This view handles the addition of vehicle categories.
    It is currently a placeholder and does not implement any functionality.
    """
    template = 'access/add_vehicle_category.html'
    context = {}
    
    if request.method == "POST":
        form = VehicleCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _("Vehicle category added successfully!"))
            return redirect('single_vehicle_upload')
        else:
            print(form.errors)
            messages.error(request, _("Form is not valid! Please check your input.{}".format(form.errors)))
    else:
        form = VehicleCategoryForm()
    context['form'] = form
    return render(request, template, context)

@login_required(login_url='signin')
def add_vehicle_access_area(request):
    """
    This view handles the vehicle access area.
    It is currently a placeholder and does not implement any functionality.
    """
    template = 'access/add_vehicle_access_area.html'
    context = {}
    
    if request.method == "POST":
        form = VehicleAccessAreaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _("Vehicle access area added successfully!"))
            return redirect('single_vehicle_upload')
        else:
            print(form.errors)
            messages.error(request, _("Form is not valid! Please check your input.{}".format(form.errors)))
    else:
        form = VehicleAccessAreaForm()
    context['form'] = form
    return render(request, template, context)

#=================allowed vehicles version 2===============================
def allowed_vehicles(request):
    template = 'access/allowed_vehicles.html'
    context = {'car_info': []}  # Always pass an empty list as default

    if request.method == "GET" and request.GET.get('form-type') == "search":
        query = request.GET.get("q", "").replace(" ", "").upper()
        
        if query:
            try:
                vehicles = AllowedVehicles.objects.filter(
                    identification_nr=query
                ).order_by("-end_date").prefetch_related('area')
                
                if vehicles.exists():
                    today = datetime.today().date()
                    # Classify permits
                    active_permits = []
                    upcoming_permits = []
                    expired_permits = []
                    
                    for v in vehicles:
                        start = v.start_date
                        end = v.end_date
                        if start and end:
                            if start <= today <= end:
                                active_permits.append(v)
                            elif start > today:
                                upcoming_permits.append(v)
                            else:
                                expired_permits.append(v)
                    
                    # Choose the best permit (active > upcoming > most recent expired)
                    best_vehicle = None
                    if active_permits:
                        best_vehicle = active_permits[0]  # first (ordered by -end_date, so latest active)
                    elif upcoming_permits:
                        best_vehicle = upcoming_permits[0]  # earliest start? Keep as is.
                    elif expired_permits:
                        best_vehicle = expired_permits[0]  # most recent expired
                    
                    if best_vehicle:
                        start_date = best_vehicle.start_date
                        end_date = best_vehicle.end_date
                        
                        if start_date <= today <= end_date:
                            # Active
                            context['car_info'] = [{
                                'owner': best_vehicle.owner,
                                'identification_nr': best_vehicle.identification_nr,
                                'area': [a.name for a in best_vehicle.area.all()],
                                'permit_nr': best_vehicle.permit_nr,
                                'start_date': best_vehicle.start_date,
                                'end_date': best_vehicle.end_date,
                                'description': best_vehicle.description,
                            }]
                            messages.success(
                                request,
                                _('Vehiculul cu numărul de înmatriculare {} este autorizat în Parcul Natural Bucegi!').format(best_vehicle.identification_nr)
                            )
                        elif start_date > today:
                            # Upcoming
                            messages.warning(
                                request,
                                _('Vehiculul cu numărul de înmatriculare {} nu este încă autorizat. Autorizația începe pe {}.').format(
                                    best_vehicle.identification_nr,
                                    start_date.strftime('%d-%m-%Y')
                                )
                            )
                        else:
                            # Expired
                            messages.error(
                                request,
                                _('Vehiculul cu numărul de înmatriculare {} are autorizația expirată pe {}.').format(
                                    best_vehicle.identification_nr,
                                    end_date.strftime('%d-%m-%Y')
                                )
                            )
                    else:
                        messages.error(request, _(f'Nu s-a găsit o autorizație valabilă pentru autovehiculul cu numărul de înmatriculare {query}.'))
                else:
                    messages.error(request, _(f'Vehiculul cu numărul de înmatriculare {query} nu este autorizat!'))
            except Exception as e:
                messages.error(request, _("A apărut o eroare: {}").format(str(e)))
        else:
            messages.error(request, _("Please enter a valid license plate number."))
    
    return render(request, template, context)

@login_required(login_url='signin')
def single_vehicle_upload(request):
    template = 'access/single_vehicle_upload.html'
    
    if request.method == "POST":
        vehicle_form = VehicleForm(request.POST)
        if vehicle_form.is_valid():
            try:
                vehicle = vehicle_form.save(commit=False)
                vehicle.owner = vehicle.owner.capitalize()
                vehicle.identification_nr = vehicle.identification_nr.replace(" ", "").upper()
                vehicle.slug = slugify(vehicle.identification_nr)
                vehicle.save()
                vehicle_form.save_m2m()
                
                messages.success(request, _("Informațiile despre vehicul salvate cu succes!"))
                return redirect('vehicles_list')
            except Exception as e:
                messages.error(request, _("A apărut o eroare: {}").format(str(e)))
        else:
            for field, errors in vehicle_form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        # Set default dates
        today = date.today()
        end_of_year = date(today.year, 12, 31)
        
        # Create form with initial values
        vehicle_form = VehicleForm(initial={
            'start_date': today,
            'end_date': end_of_year,
        })
        
        # Debug: Print to verify
        print(f"Today: {today}")
        print(f"End of year: {end_of_year}")
        print(f"Form initial: {vehicle_form.initial}")
    
    context = {
        'vehicle_form': vehicle_form,
    }
    return render(request, template, context)

#================= api for serving dropdown list data ===============================
def get_dropdown_data(request):
    categories = list(VehicleCategory.objects.values_list('title', flat=True))
    areas = list(AccessArea.objects.values_list('name', flat=True))
    return JsonResponse({
        'categories': categories,
        'areas': areas
    })

@login_required(login_url='signin')
def vehicle_detail(request, vehicle_id):
    template = 'access/vehicle_detail.html'
    
    try:
        vehicle = AllowedVehicles.objects.get(id=vehicle_id)
        context = {
            'vehicle': vehicle,
            'is_active': vehicle.start_date <= datetime.today().date() <= vehicle.end_date if vehicle.end_date else False,
            'days_remaining': (vehicle.end_date - datetime.today().date()).days if vehicle.end_date and vehicle.end_date >= datetime.today().date() else 0,
            'status': 'Active' if vehicle.start_date <= datetime.today().date() <= vehicle.end_date else 'Expired' if vehicle.end_date and vehicle.end_date < datetime.today().date() else 'Not Started',
            'areas': vehicle.area.all(),
        }
        return render(request, template, context)
    except AllowedVehicles.DoesNotExist:
        messages.error(request, _("Vehiculul nu a fost găsit."))
        return redirect('vehicles_list')

@login_required(login_url='signin')
def edit_vehicle(request, vehicle_id):
    template = 'access/edit_vehicle.html'
    
    try:
        vehicle = AllowedVehicles.objects.get(id=vehicle_id)
    except AllowedVehicles.DoesNotExist:
        messages.error(request, _("Vehiculul nu a fost găsit."))
        return redirect('vehicles_list')
    
    if request.method == "POST":
        form = VehicleForm(request.POST, instance=vehicle)
        if form.is_valid():
            form.save()
            messages.success(request, _("Informațiile despre vehicul actualizate cu succes!"))
            return redirect('vehicle_detail', vehicle_id=vehicle.pk)
        else:
            messages.error(request, _("Formularul nu este valid! Vă rugăm să verificați datele introduse. {}".format(form.errors)))
    else:
        form = VehicleForm(instance=vehicle)
    
    context = {
        'form': form,
        'vehicle': vehicle,
    }
    return render(request, template, context)

@login_required(login_url='signin')
def delete_vehicle(request, vehicle_id):
    """Delete a vehicle record"""
    
    # Get the vehicle (will return 404 if not found)
    vehicle = get_object_or_404(AllowedVehicles, id=vehicle_id)
    
    if request.method == "POST":
        # Actually delete the vehicle
        identification_nr = vehicle.identification_nr
        vehicle.delete()
        messages.success(request, _("Vehicle {} deleted successfully!").format(identification_nr))
        # Redirect to the list page after successful deletion
        return redirect('vehicles_list')
    
    context = {
        'vehicle': vehicle,
    }
    return render(request, 'access/confirm_delete.html', context)

def parse_excel_date(value):
    """
    Parses a date value from the excel file.
    """
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Invalid date format: '{text}'")
    

#=================bulk vehicle upload===============================
@login_required(login_url='signin')
def bulk_vehicle_entry(request):
    excel_form = ExcelUploadForm(request.POST or None, request.FILES or None)
    
    if request.method == "POST":
        excel_file = request.FILES["excel_file"]
        created = 0
        errors = []
        try:
            wb = openpyxl.load_workbook(excel_file, data_only=True)
            ws = wb.active
            print(ws)
            for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                vehicle_cols =list(row[:8]) if row else []
                if not vehicle_cols or not any(v is not None and str(v).strip() != "" for v in vehicle_cols):
                    continue
                try:
                    owner = str(vehicle_cols[0]).strip() if vehicle_cols[0] else ""
                    categ = str(vehicle_cols[1]).strip() if vehicle_cols[1] else ""
                    id_nr = (
                        str(vehicle_cols[2]).strip().upper().replace(" ", "").replace("-", "")
                        if vehicle_cols[2] else ""
                    )
                    zona = str(vehicle_cols[3]).strip() if vehicle_cols[3] else ""
                    nr_aviz = str(vehicle_cols[4]).strip() if vehicle_cols[4] else ""
                    if not all ([owner, categ, id_nr, zona, nr_aviz]):
                        errors.append(f"Row {idx}: Missing required fields (owner, category, license plate, area, permit number)")
                        continue
                    data_inceput = parse_excel_date(vehicle_cols[5])
                    data_sfarsit = parse_excel_date(vehicle_cols[6])
                    descriere = "" if vehicle_cols[7] is None or str(vehicle_cols[7]).strip() == "…" else str(vehicle_cols[7]).strip()

                    if AllowedVehicles.objects.filter(identification_nr=id_nr, permit_nr=nr_aviz).exists():
                        errors.append(f"Row {idx}: Vehicle {id_nr} with permit {nr_aviz} already exists.")
                        continue

                    # Get or create category and area
                    categ_obj, category_created = VehicleCategory.objects.get_or_create(title=categ)
                    zona_obj, area_created = AccessArea.objects.get_or_create(name=zona)

                    vehicle = AllowedVehicles.objects.create(
                        owner=owner,
                        categ=categ_obj,
                        identification_nr=id_nr,
                        permit_nr=nr_aviz,
                        start_date=data_inceput,
                        end_date=data_sfarsit,
                        description=descriere,
                    )
                    vehicle.area.set([zona_obj])
                    created += 1
                except Exception as row_err:
                    errors.append(f"Row {idx}: {row_err}")
                    print(f"Row {idx}: {vehicle_cols}")
            if created:
                messages.success(request, f"{created} vehicles imported successfully.")
            else:
                messages.warning(request, "No vehicles were imported.")
            for err in errors:
                messages.warning(request, err)
            return redirect("bulk_vehicle_entry")
        except Exception as e:
            messages.error(request, _("Error reading Excel file: {}").format(str(e)))
            return redirect('bulk_vehicle_entry')

    return render(request, 'access/bulk_vehicle_entry.html', {'excel_form': excel_form})

#=================bulk vehicle save======================================
@login_required(login_url='signin')
def bulk_vehicle_save(request):
    if request.method == "POST" and request.FILES.get("excel_file"):
        excel_file = request.FILES["excel_file"]
        created = 0
        errors = []
        try:
            data = json.loads(request.body)
            created = 0
            errors = []
            
            for idx, row in enumerate(data):
                if not row or not any(row):
                    continue
                
                try:
                    # Validate required fields
                    if len(row) < 7:
                        errors.append(f"Row {idx + 1}: Missing required fields")
                        continue
                    
                    owner = str(row[0]).strip() if row[0] else ""
                    categ = str(row[1]).strip() if row[1] else ""
                    identification_nr = str(row[2]).strip().upper().replace(" ", "") if row[2] else ""
                    zona = str(row[3]).strip() if row[3] else ""
                    nr_aviz = str(row[4]).strip() if row[4] else ""
                    
                    if not all([owner, categ, identification_nr, zona, nr_aviz]):
                        errors.append(f"Row {idx + 1}: Missing required fields (owner, category, license plate, area, permit number)")
                        continue
                    
                    # Get or create category
                    categ_obj, _ = VehicleCategory.objects.get_or_create(title=categ)
                    
                    # Get or create area
                    zona_obj, _ = AccessArea.objects.get_or_create(name=zona)
                    
                    # Parse dates
                    data_inceput = None
                    data_sfarsit = None
                    
                    if row[5]:
                        try:
                            data_inceput = datetime.strptime(str(row[5]), '%Y-%m-%d').date()
                        except ValueError:
                            errors.append(f"Row {idx + 1}: Invalid start date format. Use YYYY-MM-DD")
                            continue
                    
                    if row[6]:
                        try:
                            data_sfarsit = datetime.strptime(str(row[6]), '%Y-%m-%d').date()
                        except ValueError:
                            errors.append(f"Row {idx + 1}: Invalid end date format. Use YYYY-MM-DD")
                            continue
                    
                    descriere = str(row[7]).strip() if len(row) > 7 and row[7] else ""
                    
                    # Check for duplicate
                    existing = AllowedVehicles.objects.filter(identification_nr=identification_nr).first()
                    if existing:
                        errors.append(f"Row {idx + 1}: Vehicle {identification_nr} already exists (Permit: {existing.permit_nr})")
                        continue
                    
                    # Create vehicle
                    vehicle = AllowedVehicles.objects.create(
                        owner=owner,
                        categ=categ_obj,
                        identification_nr=identification_nr,
                        permit_nr=nr_aviz,
                        start_date=data_inceput,
                        end_date=data_sfarsit,
                        description=descriere,
                    )
                    vehicle.area.set([zona_obj])
                    created += 1
                    
                except Exception as inner_e:
                    errors.append(f"Row {idx + 1}: {str(inner_e)}")
                    traceback.print_exc()
            
            if errors:
                return JsonResponse({
                    'message': f"{created} vehicles saved with {len(errors)} errors.",
                    'errors': errors
                }, status=207)  # Multi-Status
            else:
                return JsonResponse({'message': f"{created} vehicles saved successfully."})
                
        except Exception as e:
            print("Data received:", request.body.decode())
            traceback.print_exc()
            return JsonResponse({'message': f"Error: {str(e)}"}, status=400)
    
    return JsonResponse({'message': 'Invalid request'}, status=405)

#=================registered vehicles list===============================
@login_required(login_url='signin')
def registered_vehicles_list(request):
    template = 'access/registered_vehicles_list.html'

    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()
    area_id = request.GET.get('area', '').strip()
    selected_year   = request.GET.get('year', '').strip()
    selected_status = request.GET.get('status', '').strip()

    today = timezone.now().date()
    vehicles = AllowedVehicles.objects.all().order_by('-timestamp').prefetch_related('area')
    
    if query:
        vehicles = vehicles.filter(
            Q(identification_nr__icontains=query) |
            Q(owner__icontains=query)
        )
    
    if category_id:
        vehicles = vehicles.filter(categ_id=category_id)
    
    if area_id:
        vehicles = vehicles.filter(area__id=area_id)

    if selected_year:
        vehicles = vehicles.filter(start_date__year=selected_year)

    if selected_status == 'active':
        vehicles = vehicles.filter(end_date__gte=today)
    elif selected_status == 'expired':
        vehicles = vehicles.filter(end_date__lt=today)

    authorization_years = [
        d.year for d in AllowedVehicles.objects.dates('start_date', 'year', order='DESC')
    ]

    paginator = Paginator(vehicles, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'vehicles':            page_obj,
        'categories':          VehicleCategory.objects.all(),
        'areas':               AccessArea.objects.all(),
        'authorization_years': authorization_years,   # ← year dropdown
        'query':               query,
        'selected_category':   category_id,
        'selected_area':       area_id,
        'selected_year':       selected_year,         # ← keeps year selected
        'selected_status':     selected_status,       # ← keeps status selected
    }
    return render(request, template, context)

#=================laws===============================
def laws(request):
    template = "laws/laws.html"
    laws_list = Law.objects.all().order_by('-publish_date')
    
    paginator = Paginator(laws_list, 10)  # Show 10 laws per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        "laws": page_obj,
        "page_obj": page_obj,
    }
    return render(request, template, context)
#=================search laws===============================
def search_laws(request):
    template = "laws/search_laws.html"
    title = request.GET.get('title', '')
    doc_nr = request.GET.get('doc_nr', '')
    publish_year = request.GET.get('publish_year', '')
    doc_type = request.GET.get('doc_type', '')

    # Build query
    query = Q()
    
    if title:
        query &= Q(title__icontains=title)
    if doc_nr:
        query &= Q(doc_nr__icontains=doc_nr)
    if publish_year:
        try:
            year = int(publish_year)
            query &= Q(publish_date__year=year)
        except ValueError:
            pass
    if doc_type:
        query &= Q(doc_type__icontains=doc_type)  # Fixed this line
    
    laws = Law.objects.filter(query) if query else Law.objects.none()
    
    context = {
        'laws': laws,
        'search_params': {
            'title': title,
            'doc_nr': doc_nr,
            'publish_year': publish_year,
            'doc_type': doc_type,
        }
    }
    return render(request, template, context)