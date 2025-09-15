from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
import json
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Product, Category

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

@login_required
def checkout(request):
    if request.method == 'POST':
        # DEBUG: Vamos a ver qué datos llegan
        print("=== DEBUG CHECKOUT ===")
        print("POST data:", request.POST)
        print("===================")
        
        # Obtener datos del formulario
        delivery_address = request.POST.get('delivery_address')
        delivery_phone = request.POST.get('delivery_phone')
        notes = request.POST.get('notes', '')
        cart_data = request.POST.get('cart_data')
        
        print(f"Dirección: '{delivery_address}'")
        print(f"Teléfono: '{delivery_phone}'")
        print(f"Cart data: '{cart_data}'")
        
        # Validar campos requeridos
        if not delivery_address or not delivery_phone:
            messages.error(request, 'Dirección y teléfono son obligatorios')
            return render(request, 'products/checkout.html')
        
        try:
            # Parsear los datos del carrito
            cart_items = json.loads(cart_data) if cart_data else []
            
            if not cart_items:
                messages.error(request, 'El carrito está vacío')
                return redirect('products:cart')
            
            # Calcular total
            total = 0
            valid_items = []
            
            for item in cart_items:
                try:
                    product = Product.objects.get(id=item['id'], is_available=True)
                    item_total = float(item['price']) * int(item['quantity'])
                    total += item_total
                    valid_items.append({
                        'product': product,
                        'quantity': int(item['quantity']),
                        'price': float(item['price'])
                    })
                except Product.DoesNotExist:
                    messages.error(request, f'Producto no encontrado: {item.get("name", "Desconocido")}')
                    return redirect('products:cart')
            
            # Crear el pedido
            from orders.models import Order, OrderItem
            
            print(f"Creando pedido con dirección: '{delivery_address}'")
            
            order = Order.objects.create(
                user=request.user,
                total_amount=total,
                delivery_address=delivery_address.strip(),  # Limpiamos espacios
                delivery_phone=delivery_phone.strip(),
                notes=notes.strip()
            )
            
            # Crear los items del pedido
            for item in valid_items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=item['price']
                )
            
            messages.success(request, f'¡Pedido #{order.id} creado exitosamente! 🎉')
            return redirect('products:order_success', order_id=order.id)
            
        except json.JSONDecodeError:
            messages.error(request, 'Error en los datos del carrito')
            return redirect('products:cart')
        except Exception as e:
            print(f"Error completo: {e}")
            messages.error(request, f'Error al procesar el pedido: {str(e)}')
            return render(request, 'products/checkout.html')
    
    return render(request, 'products/checkout.html')

@login_required
def order_success(request, order_id):
    try:
        from orders.models import Order
        order = Order.objects.get(id=order_id, user=request.user)
        return render(request, 'products/order_success.html', {'order': order})
    except Order.DoesNotExist:
        messages.error(request, 'Pedido no encontrado')
        return redirect('products:catalog')

def logout_view(request):
    logout(request)
    messages.success(request, '¡Hasta luego! 👋')
    return redirect('products:catalog')

@login_required
def my_orders(request):
    from orders.models import Order
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')
    return render(request, 'products/my_orders.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    from orders.models import Order
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        return render(request, 'products/order_detail.html', {'order': order})
    except Order.DoesNotExist:
        messages.error(request, 'Pedido no encontrado')
        return redirect('products:my_orders')
    

@staff_member_required
def admin_dashboard(request):
    from orders.models import Order, OrderItem
    
    # Estadísticas de hoy
    today = timezone.now().date()
    today_orders = Order.objects.filter(created_at__date=today)
    today_sales = today_orders.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Estadísticas generales
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    
    # Productos más vendidos (últimos 30 días)
    last_30_days = timezone.now() - timedelta(days=30)
    popular_products = OrderItem.objects.filter(
        order__created_at__gte=last_30_days
    ).values(
        'product__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('quantity') * Sum('price')
    ).order_by('-total_sold')[:5]
    
    # Ventas por día (últimos 7 días)
    last_7_days = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        day_sales = Order.objects.filter(
            created_at__date=date
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        last_7_days.append({
            'date': date.strftime('%d/%m'),
            'sales': float(day_sales)
        })
    
    # Pedidos por estado
    orders_by_status = Order.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status')
    
    context = {
        'today_orders_count': today_orders.count(),
        'today_sales': today_sales,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'popular_products': popular_products,
        'last_7_days': last_7_days,
        'orders_by_status': orders_by_status,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)  

@staff_member_required
def admin_orders(request):
    from orders.models import Order
    
    status_filter = request.GET.get('status', '')
    
    orders = Order.objects.select_related('user').prefetch_related('items__product')
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    orders = orders.order_by('-created_at')
    
    context = {
        'orders': orders,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    }
    
    return render(request, 'admin_panel/orders.html', context)  

@staff_member_required
def update_order_status(request, order_id):
    from orders.models import Order
    
    if request.method == 'POST':
        try:
            order = Order.objects.get(id=order_id)
            new_status = request.POST.get('status')
            
            if new_status in dict(Order.STATUS_CHOICES):
                order.status = new_status
                order.save()
                messages.success(request, f'Estado del pedido #{order_id} actualizado a {order.get_status_display()}')
            else:
                messages.error(request, 'Estado inválido')
                
        except Order.DoesNotExist:
            messages.error(request, 'Pedido no encontrado')
    
    return redirect('products:admin_orders')