"""Traduction entre les agrégats de la boutique et les lignes des tables.

Les objets valeur (Address, Money) sont rangés à plat dans les colonnes de leur entité.
"""

from app.adapter.postgres.models import (
    CustomerModel,
    OrderLineModel,
    OrderModel,
    OrderReturnModel,
    ProductModel,
)
from app.domain.address import Address
from app.domain.catalog import Product
from app.domain.customer import Customer
from app.domain.money import Money
from app.domain.order import Order, OrderLine, OrderStatus, ReturnRequest

# --- Client ---------------------------------------------------------------------


def to_customer(model: CustomerModel) -> Customer:
    address = None
    if (
        model.address_street is not None
        and model.address_postal_code is not None
        and model.address_city is not None
        and model.address_country is not None
    ):
        address = Address(
            street=model.address_street,
            postal_code=model.address_postal_code,
            city=model.address_city,
            country=model.address_country,
        )
    return Customer(id=model.id, name=model.name, email=model.email, address=address)


def to_customer_model(customer: Customer) -> CustomerModel:
    address = customer.address
    return CustomerModel(
        id=customer.id,
        name=customer.name,
        email=customer.email,
        address_street=address.street if address else None,
        address_postal_code=address.postal_code if address else None,
        address_city=address.city if address else None,
        address_country=address.country if address else None,
    )


# --- Produit ----------------------------------------------------------------------


def to_product(model: ProductModel) -> Product:
    return Product(
        id=model.id,
        sku=model.sku,
        name=model.name,
        description=model.description,
        price=Money(model.price_amount, model.price_currency),
        stock=model.stock,
        is_returnable=model.is_returnable,
        warranty_years=model.warranty_years,
    )


def to_product_model(product: Product) -> ProductModel:
    return ProductModel(
        id=product.id,
        sku=product.sku,
        name=product.name,
        description=product.description,
        price_amount=product.price.montant,
        price_currency=product.price.devise,
        stock=product.stock,
        is_returnable=product.is_returnable,
        warranty_years=product.warranty_years,
    )


# --- Commande : une ligne dans orders + ses lignes + ses retours --------------------


def to_order(model: OrderModel) -> Order:
    return Order(
        id=model.id,
        customer_id=model.customer_id,
        status=OrderStatus(model.status),
        shipping_address=Address(
            street=model.shipping_street,
            postal_code=model.shipping_postal_code,
            city=model.shipping_city,
            country=model.shipping_country,
        ),
        lines=tuple(
            OrderLine(
                product_id=line.product_id,
                product_name=line.product_name,
                unit_price=Money(line.unit_price_amount, line.unit_price_currency),
                quantity=line.quantity,
                is_returnable=line.is_returnable,
            )
            for line in model.lines  # déjà triées par position (order_by de la relation)
        ),
        returns=tuple(
            ReturnRequest(
                product_id=request.product_id,
                quantity=request.quantity,
                requested_at=request.requested_at,
            )
            for request in model.returns
        ),
        placed_at=model.placed_at,
        shipped_at=model.shipped_at,
        delivered_at=model.delivered_at,
    )


def to_order_model(order: Order) -> OrderModel:
    address = order.shipping_address
    return OrderModel(
        id=order.id,
        customer_id=order.customer_id,
        status=order.status.value,
        shipping_street=address.street,
        shipping_postal_code=address.postal_code,
        shipping_city=address.city,
        shipping_country=address.country,
        placed_at=order.placed_at,
        shipped_at=order.shipped_at,
        delivered_at=order.delivered_at,
        lines=[
            OrderLineModel(
                order_id=order.id,
                product_id=line.product_id,
                position=position,
                product_name=line.product_name,
                unit_price_amount=line.unit_price.montant,
                unit_price_currency=line.unit_price.devise,
                quantity=line.quantity,
                is_returnable=line.is_returnable,
            )
            for position, line in enumerate(order.lines)
        ],
        returns=[
            OrderReturnModel(
                order_id=order.id,
                position=position,
                product_id=request.product_id,
                quantity=request.quantity,
                requested_at=request.requested_at,
            )
            for position, request in enumerate(order.returns)
        ],
    )
