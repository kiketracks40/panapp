from django.shortcuts import render, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count
from django.contrib.auth import authenticate, login, logout
from orders.models import Order
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Product, Category

@staff_member_required
def dashboard(request):
    # Estadísticas generales
    today_orders = Order.objects.filter(created_at__date=timezone.now().date())
    total_sales_today = today_orders.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Productos más vendidos
    popular_products = Product.objects.annotate(
        total_sold=Count('orderitem')
    ).order_by('-total_sold')[:5]
    
    # Pedidos por estado
    orders_by_status = Order.objects.values('status').annotate(
        count=Count('id')
    )
    
    context = {
        'today_orders_count': today_orders.count(),
        'total_sales_today': total_sales_today,
        'popular_products': popular_products,
        'orders_by_status': orders_by_status,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)

def catalog(request):
    products = Product.objects.filter(is_available=True)
    categories = Category.objects.filter(is_active=True)
    
    context = {
        'products': products,
        'categories': categories,
    }
    return render(request, 'products/catalog.html', context)


def cart(request):
    return render(request, 'products/cart.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'¡Bienvenido {user.first_name or user.username}! 🎉')
            return redirect('products:catalog')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
    
    return render(request, 'products/login.html')

def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        first_name = request.POST['first_name']
        password1 = request.POST['password1']
        password2 = request.POST['password2']
        
        # Validaciones básicas
        if password1 != password2:
            messages.error(request, 'Las contraseñas no coinciden')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'El usuario ya existe')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'El email ya está registrado')
        else:
            # Crear usuario
            user = User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                password=password1
            )
            messages.success(request, '¡Cuenta creada exitosamente! Ya puedes iniciar sesión 🎉')
            return redirect('products:login')
    
    return render(request, 'products/register.html')


def logout_view(request):
    logout(request)
    messages.success(request, '¡Hasta luego! 👋')
    return redirect('products:catalog')


# Create your views here.
