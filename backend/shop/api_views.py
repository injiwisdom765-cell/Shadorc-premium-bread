from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from .forms import CustomerRegistrationForm
from .models import Branch, Category, CustomerProfile, Product
from .views import CheckoutError, _create_orders, _prepare_checkout


def _profile_payload(user):
    profile = CustomerProfile.objects.filter(user=user).first()
    if not profile:
        return None
    return {
        "full_name": profile.full_name,
        "phone": profile.phone,
        "account_type": profile.account_type,
        "business_name": profile.business_name,
    }


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def catalog(request):
    branches = list(Branch.objects.filter(is_active=True))
    categories = list(
        Category.objects.filter(is_active=True, branch__is_active=True)
        .select_related("branch")
    )
    products = (
        Product.objects.filter(
            branch__is_active=True,
            category__is_active=True,
        )
        .select_related("branch", "category")
        .order_by("category__name", "name")
    )
    return Response({
        "branches": [
            {
                "id": branch.id,
                "name": branch.display_name,
                "address": branch.address or "Address not provided",
                "opening_hours": branch.opening_hours or "Hours not provided",
                "minimum_retailer_order_amount": str(
                    branch.minimum_retailer_order_amount
                ),
            }
            for branch in branches
        ],
        "categories": [
            {
                "id": category.id,
                "branch_id": category.branch_id,
                "name": category.name,
            }
            for category in categories
        ],
        "products": [
            {
                "id": product.id,
                "branch_id": product.branch_id,
                "branch_name": product.branch.display_name,
                "category_id": product.category_id,
                "category": product.category.name,
                "name": product.name,
                "size": product.size,
                "description": product.description,
                "price": str(product.price),
                "image": (
                    request.build_absolute_uri(product.image.url)
                    if product.image
                    else ""
                ),
                "order_type": product.order_type,
                "in_stock": product.in_stock,
                "stock_quantity": product.stock_quantity,
            }
            for product in products
        ],
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def register(request):
    form = CustomerRegistrationForm(data=request.data)
    if not form.is_valid():
        return Response(
            {"errors": form.errors.get_json_data()},
            status=status.HTTP_400_BAD_REQUEST,
        )
    with transaction.atomic():
        user = form.save()
        token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {
            "token": token.key,
            "email": user.email,
            "profile": _profile_payload(user),
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def login(request):
    email = str(request.data.get("email", "")).strip().lower()
    password = request.data.get("password", "")
    if not email or not isinstance(password, str):
        return Response(
            {"error": "Enter your email address and password."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = authenticate(request, username=email, password=password)
    if user is None:
        return Response(
            {"error": "The email address or password is incorrect."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        "token": token.key,
        "email": user.email,
        "profile": _profile_payload(user),
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([UserRateThrottle])
def create_order(request):
    if not isinstance(request.data, dict):
        return Response(
            {"error": "Invalid order request."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        with transaction.atomic():
            checkout = _prepare_checkout(request, request.data, require_whatsapp=True)
            _, orders = _create_orders(checkout, "whatsapp")
    except CheckoutError as error:
        return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"orders": orders}, status=status.HTTP_201_CREATED)
