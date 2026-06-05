from rest_framework import serializers
from django.contrib.auth.models import User 
from .models import Category, Cart, MenuItem, Order, OrderItem





class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields =['id', 'slug','title']
        
        
        
class MenuItemSerialezer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(queryset =Category.objects.all(),source ='category')
    
    
    class Meta:
        model = MenuItem
        fields =['id','title','price','featured','category','category_id']
        
        
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model= User
        fields = ['id', 'username', 'email']
        
        
class CartSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True, default = serializers.CurrentUserDefault())
    
    menuitem = MenuItemSerialezer(read_only=True)
    menuitem_id = serializers.PrimaryKeyRelatedField(queryset=MenuItem.objects.all(), source= 'menuitem')
    
        
    
    class Meta:
        model = Cart
        fields = [
            'id',
            'user',
            'menuitem',
            'menuitem_id',
            'quantity',
            'unit_price',
            'price'
        ]    
    
    
class OrderItemSerializer(serializers.ModelSerializer):

    # Show menu item details
    menuitem = MenuItemSerialezer(read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id',
            'menuitem',
            'quantity',
            'unit_price',
            'price'
        ]


class OrderSerializer(serializers.ModelSerializer):

    # Show customer username
    user = UserSerializer(read_only=True)

    
    delivery_crew = UserSerializer(read_only=True)

    # Allow manager to assign delivery crew by id
    delivery_crew_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='delivery_crew',
        write_only=True,
        required=False
    )

    # Show all order items inside the order
    order_items = OrderItemSerializer(many=True, read_only=True, source='orderitem_set')

    class Meta:
          model = Order
          fields = [
            'id',
            'user',
            'delivery_crew',
            'delivery_crew_id',
            'status',
            'total',
            'date',
            'order_items'
            ]