from __future__ import annotations

from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from sqlalchemy.orm import mapped_column, Mapped, relationship
from sqlalchemy import String, Table, Column, ForeignKey
from typing import List
import logging

logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)

# MySQL database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:LucaAugust23@localhost/e_commerce'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy and Marshmallow (ONLY HERE)
db = SQLAlchemy(app)
ma = Marshmallow(app)

# -----------------------------
# MODELS
# -----------------------------

class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    orders: Mapped[List["Order"]] = relationship("Order", back_populates="user")


class Order(db.Model):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    total_amount: Mapped[float] = mapped_column(nullable=False)
    date: Mapped[str] = mapped_column(String(100), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="orders")
    products: Mapped[List["Product"]] = relationship(
        "Product",
        secondary="order_products",
        back_populates="orders"
    )


class Product(db.Model):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(nullable=False)
    stock: Mapped[int] = mapped_column(nullable=False)

    orders: Mapped[List["Order"]] = relationship(
        "Order",
        secondary="order_products",
        back_populates="products"
    )

# Association table for many-to-many relationship between Orders and Products
order_products = Table(
    "order_products",
    db.metadata,
    Column("order_id", ForeignKey("orders.id"), primary_key=True),
    Column("product_id", ForeignKey("products.id"), primary_key=True)
)

# Marshmallow Schemas and validations
class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        include_relationships = True
        load_instance = True


class OrderSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Order
        include_relationships = True
        load_instance = True


class ProductSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Product
        include_relationships = True
        load_instance = True


user_schema = UserSchema()
users_schema = UserSchema(many=True)
order_schema = OrderSchema()
orders_schema = OrderSchema(many=True)
product_schema = ProductSchema()
products_schema = ProductSchema(many=True)

# CRUD endpoints for User
@app.route('/users', methods=['POST'])
def create_user():
    try:
        data = request.json
        new_user = User(username=data['username'], email=data['email'])
        db.session.add(new_user)
        db.session.commit()
        return user_schema.jsonify(new_user), 201
    except Exception as e:
        logging.error(f"Error creating user: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/users', methods=['GET'])
def get_users():
    try:
        all_users = User.query.all()
        result = users_schema.dump(all_users)
        return jsonify(result), 200
    except Exception as e:
        logging.error(f"Error fetching users: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/users/<int:id>', methods=['GET'])
def get_user(id):
    try:
        user = User.query.get(id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        return user_schema.jsonify(user), 200
    except Exception as e:
        logging.error(f"Error fetching user: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/users/<int:id>', methods=['PUT'])
def update_user(id):
    try:
        data = request.json
        user = User.query.get(id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        user.username = data['username']
        user.email = data['email']
        db.session.commit()
        return user_schema.jsonify(user), 200
    except Exception as e:
        logging.error(f"Error updating user: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    try:
        user = User.query.get(id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        db.session.delete(user)
        db.session.commit()
        return jsonify({"message": f"User {id} deleted successfully"}), 200
    except Exception as e:
        logging.error(f"Error deleting user: {e}")
        return jsonify({"error": str(e)}), 400

# CRUD endpoints for Order
@app.route('/orders', methods=['POST'])
def create_order():
    try:
        data = request.json
        new_order = Order(
            user = User.query.get(data['user_id']),
            total_amount=data['total_amount'],
            date=data['date']
        )
        db.session.add(new_order)
        db.session.commit()
        return order_schema.jsonify(new_order), 201
    except Exception as e:
        logging.error(f"Error creating order: {e}")
        return jsonify({"error": str(e)}), 400
    

@app.route('/orders', methods=['GET'])
def get_orders():
    try:
        all_orders = Order.query.all()
        result = orders_schema.dump(all_orders)
        return jsonify(result), 200
    except Exception as e:
        logging.error(f"Error fetching orders: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/orders/<int:id>', methods=['GET'])
def get_order(id):
    try:
        order = Order.query.get(id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        return order_schema.jsonify(order), 200
    except Exception as e:
        logging.error(f"Error fetching order: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/orders/<int:id>', methods=['PUT'])
def update_order(id):
    try:
        data = request.json
        order = Order.query.get(id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        order.user_id = data['user_id']
        order.total_amount = data['total_amount']
        order.date = data['date']
        db.session.commit()
        return order_schema.jsonify(order), 200
    except Exception as e:
        logging.error(f"Error updating order: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/orders/<int:id>', methods=['DELETE'])
def delete_order(id):
    try:
        order = Order.query.get(id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        db.session.delete(order)
        db.session.commit()
        return jsonify({"message": f"Order {id} deleted successfully"}), 200
    except Exception as e:
        logging.error(f"Error deleting order: {e}")
        return jsonify({"error": str(e)}), 400
    

# CRUD endpoints for Product
@app.route('/products', methods=['GET'])
def get_products():
    try:
        all_products = Product.query.all()
        result = products_schema.dump(all_products)
        return jsonify(result), 200
    except Exception as e:
        logging.error(f"Error fetching products: {e}")
        return jsonify({"error": str(e)}), 400

@app.route('/products/<int:id>', methods=['GET'])
def get_product(id):
    try:
        product = Product.query.get(id)
        if not product:
            return jsonify({"error": "Product not found"}), 404
        
        return product_schema.jsonify(product), 200

    except Exception as e:
        logging.error(f"Error fetching product: {e}")
        return jsonify({"error": str(e)}), 400



@app.route('/products/<int:id>', methods=['PUT'])
def update_product(id):
    try:
        data = request.json

        product = Product.query.get(id)
        if not product:
            return jsonify({"error": "Product not found"}), 404

        product.product_name = data.get('product_name', product.product_name)
        product.price = data.get('price', product.price)
        product.stock = data.get('stock', product.stock)

        db.session.commit()
        return product_schema.jsonify(product), 200

    except Exception as e:
        logging.error(f"Error updating product: {e}")
        return jsonify({"error": str(e)}), 400



@app.route('/products/<int:id>', methods=['DELETE'])
def delete_product(id):
    try:
        product = Product.query.get(id)
        if not product:
            return jsonify({"error": "Product not found"}), 404

        db.session.delete(product)
        db.session.commit()

        return jsonify({"message": f"Product {id} deleted successfully"}), 200

    except Exception as e:
        logging.error(f"Error deleting product: {e}")
        return jsonify({"error": str(e)}), 400

# POST endpoint to create a new product
@app.route('/products', methods=['POST'])
def create_product():
    try:
        data = request.json
        new_product = Product(
            product_name=data['product_name'],
            price=data['price'],
            stock=data['stock']
        )
        db.session.add(new_product)
        db.session.commit()
        return product_schema.jsonify(new_product), 201
    except Exception as e:
        logging.error(f"Error creating product: {e}")
        return jsonify({"error": str(e)}), 400


@app.route('/health')
def health_check():
    try:
        # Test database connection
        db.session.execute('SELECT 1')
        return {'status': 'healthy', 'database': 'connected'}, 200
    except Exception as e:
        return jsonify(e.messages), 400

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database tables created.")
        
    print("Starting Flask app...")
    print("Running on http://127.0.0.1:5000/ (Press CTRL+C to quit)")
    app.run(debug=True)