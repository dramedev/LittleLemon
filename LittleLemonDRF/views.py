from datetime import date
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User, Group
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer,
    MenuItemSerialezer,
    CartSerializer,
    OrderSerializer,
    UserSerializer
)


# Category list and create
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def categories(request):

    # Everyone can view categories
    if request.method == 'GET':
        categories = Category.objects.all()
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data)

    # Only admin can create category
    if request.method == 'POST':
        if request.user.is_superuser:
            serializer = CategorySerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response({'message': 'Only admin can add categories'}, status=403)


# Menu items list and create
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def menu_items(request):

    if request.method == 'GET':
        items = MenuItem.objects.select_related('category').all()

        # Filter by category title
        category = request.query_params.get('category')
        if category:
            items = items.filter(category__title__icontains=category)

        # Sort by price
        ordering = request.query_params.get('ordering')
        if ordering:
            items = items.order_by(ordering)

        serializer = MenuItemSerialezer(items, many=True)
        return Response(serializer.data)
    
    # Only admin can add menu items
    if request.method == 'POST':
        if request.user.is_superuser:
            serializer = MenuItemSerialezer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response({'message': 'Only admin can add menu items'}, status=403)
    
    
# Manager group endpoint
@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAdminUser])
def managers(request):

    users = User.objects.filter(groups__name='Manager')

    # Admin can see all managers
    if request.method == 'GET':
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    username = request.data.get('username')
    user = get_object_or_404(User, username=username)
    manager_group = Group.objects.get(name='Manager')

    # Add user to manager group
    if request.method == 'POST':
        manager_group.user_set.add(user)
        return Response({'message': 'User added to manager group'})
    
    if request.method == 'DELETE':
        manager_group.user_set.remove(user)
        return Response({'message': 'User removed from manager group'})



@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def delivery_crew(request):

    # Only managers can access this endpoint
    if not request.user.groups.filter(name='Manager').exists():
        return Response({'message': 'Only managers allowed'}, status=403)

    users = User.objects.filter(groups__name='Delivery crew')

    if request.method == 'GET':
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    username = request.data.get('username')
    user = get_object_or_404(User, username=username)
    delivery_group = Group.objects.get(name='Delivery crew')

    if request.method == 'POST':
        delivery_group.user_set.add(user)
        return Response({'message': 'User added to delivery crew'})

    if request.method == 'DELETE':
        delivery_group.user_set.remove(user)
        return Response({'message': 'User removed from delivery crew'})

# Cart endpoint
@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def cart_menu_items(request):

    # Show logged in user's cart items
    if request.method == 'GET':
        cart = Cart.objects.filter(user=request.user)
        serializer = CartSerializer(cart, many=True)
        return Response(serializer.data)

    # Add item to cart
    if request.method == 'POST':
        menuitem = get_object_or_404(MenuItem, pk=request.data['menuitem_id'])
        quantity = int(request.data['quantity'])

        cart_item, created = Cart.objects.get_or_create(
            user=request.user,
            menuitem=menuitem,
            defaults={
                'quantity': quantity,
                'unit_price': menuitem.price,
                'price': quantity * menuitem.price
            }
        )

        # If item already exists, update quantity
        if not created:
            cart_item.quantity += quantity
            cart_item.price = cart_item.quantity * cart_item.unit_price
            cart_item.save()

        return Response({'message': 'Item added to cart'})

    # Empty cart
    if request.method == 'DELETE':
        Cart.objects.filter(user=request.user).delete()
        return Response({'message': 'Cart emptied'})


# Orders endpoint
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def orders(request):

    # Manager sees all orders
    if request.user.groups.filter(name='Manager').exists():
        orders = Order.objects.all()

    # Delivery crew sees only assigned orders
    elif request.user.groups.filter(name='Delivery crew').exists():
        orders = Order.objects.filter(delivery_crew=request.user)

    # Customer sees only own orders
    else:
        orders = Order.objects.filter(user=request.user)

    # Get orders
    if request.method == 'GET':
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    # Customer creates order
    if request.method == 'POST':
        cart_items = Cart.objects.filter(user=request.user)

        if not cart_items.exists():
            return Response({'message': 'Cart is empty'}, status=400)

        total = sum(item.price for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total=total,
            date=date.today()
        )

        for item in cart_items:
            OrderItem.objects.create(
                user=request.user,
                order=order,
                menuitem=item.menuitem,
                quantity=item.quantity,
                unit_price=item.unit_price,
                price=item.price
            )

        # Empty cart after order is created
        cart_items.delete()

        return Response({'message': 'Order created successfully'})
    
@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def single_menu_item(request, pk):

    item = get_object_or_404(MenuItem, pk=pk)

    # Get one item
    if request.method == 'GET':
        serializer = MenuItemSerialezer(item)
        return Response(serializer.data)


    # Only admin can update items
    if request.method in ['PUT', 'PATCH']:

        if not request.user.is_superuser:
            return Response(
                {'message': 'Only admin can update menu items'},
                status=403
            )

        serializer = MenuItemSerialezer(
            item,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


    # Delete item
    if request.method == 'DELETE':

        if not request.user.is_superuser:
            return Response(
                {'message': 'Only admin can delete menu items'},
                status=403
            )

        item.delete()

        return Response(status=204)