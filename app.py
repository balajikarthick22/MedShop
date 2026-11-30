from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date, timedelta



import os

app = Flask(__name__)

database_url = os.environ.get("DATABASE_URL", "sqlite:///medical_shop.db")

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

@app.route("/db-check")
def db_check():
    try:
        result = db.session.execute(
            db.text("SELECT current_database(), version()")
        )
        database_name, version = result.fetchone()

        if "PostgreSQL" in version:
            return f"""
                PostgreSQL Connected Successfully!<br>
                Database: {database_name}<br>
                Version: {version}
            """

        return "Connected, but not using PostgreSQL."

    except Exception as e:
        db.session.rollback()
        return f"Database Connection Failed: {str(e)}", 500

class Medicine(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    generic_name = db.Column(
        db.String(150)
    )

    category = db.Column(
        db.String(100)
    )

    manufacturer = db.Column(
        db.String(150)
    )

    minimum_stock = db.Column(
        db.Integer,
        default=10
    )


# =========================================================
# MEDICINE BATCH / STOCK MODEL
# =========================================================

class MedicineBatch(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    medicine_id = db.Column(
        db.Integer,
        db.ForeignKey("medicine.id"),
        nullable=False
    )

    batch_number = db.Column(
        db.String(100),
        nullable=False
    )

    expiry_date = db.Column(
        db.Date,
        nullable=False
    )

    purchase_price = db.Column(
        db.Float,
        nullable=False
    )

    selling_price = db.Column(
        db.Float,
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    medicine = db.relationship(
        "Medicine",
        backref="batches"
    )


# =========================================================
# CUSTOMER MODEL
# =========================================================

class Customer(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    phone = db.Column(
        db.String(20)
    )

    email = db.Column(
        db.String(150)
    )

    address = db.Column(
        db.String(250)
    )


# =========================================================
# SALE MODEL
# =========================================================

class Sale(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    invoice_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customer.id"),
        nullable=True
    )

    sale_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    total_amount = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    customer = db.relationship(
        "Customer",
        backref="sales"
    )


# =========================================================
# SALE ITEM MODEL
# =========================================================

class SaleItem(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    sale_id = db.Column(
        db.Integer,
        db.ForeignKey("sale.id"),
        nullable=False
    )

    medicine_batch_id = db.Column(
        db.Integer,
        db.ForeignKey("medicine_batch.id"),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    selling_price = db.Column(
        db.Float,
        nullable=False
    )

    subtotal = db.Column(
        db.Float,
        nullable=False
    )

    sale = db.relationship(
        "Sale",
        backref="items"
    )

    medicine_batch = db.relationship(
        "MedicineBatch"
    )


# =========================================================
# CREATE DATABASE TABLES
# =========================================================

with app.app_context():
    db.create_all()


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/")
def home():

    total_medicines = Medicine.query.count()

    total_stock = (
        db.session.query(
            db.func.sum(MedicineBatch.quantity)
        ).scalar()
        or 0
    )

    low_stock = (
        MedicineBatch.query
        .join(Medicine)
        .filter(
            MedicineBatch.quantity <= Medicine.minimum_stock
        )
        .all()
    )

    today = date.today()

    today_sales = Sale.query.filter(
        db.func.date(Sale.sale_date) == today
    ).all()

    today_sales_amount = sum(
        sale.total_amount
        for sale in today_sales
    )

    expiry_limit = today + timedelta(days=30)

    expiring_stock = (
        MedicineBatch.query
        .filter(
            MedicineBatch.expiry_date >= today,
            MedicineBatch.expiry_date <= expiry_limit,
            MedicineBatch.quantity > 0
        )
        .order_by(
            MedicineBatch.expiry_date.asc()
        )
        .all()
    )

    recent_sales = (
        Sale.query
        .order_by(Sale.id.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        total_medicines=total_medicines,
        total_stock=total_stock,
        low_stock=low_stock,
        today_sales_amount=today_sales_amount,
        expiring_stock=expiring_stock,
        recent_sales=recent_sales
    )


# =========================================================
# MEDICINES
# =========================================================

@app.route("/medicines")
def medicines():

    all_medicines = (
        Medicine.query
        .order_by(Medicine.id.desc())
        .all()
    )

    return render_template(
        "medicines.html",
        medicines=all_medicines
    )


# =========================================================
# ADD MEDICINE
# =========================================================

@app.route(
    "/add-medicine",
    methods=["GET", "POST"]
)
def add_medicine():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        generic_name = request.form.get(
            "generic_name",
            ""
        ).strip()

        category = request.form.get(
            "category",
            ""
        ).strip()

        manufacturer = request.form.get(
            "manufacturer",
            ""
        ).strip()

        minimum_stock_text = request.form.get(
            "minimum_stock",
            "10"
        ).strip()

        if not name:
            return "Medicine name is required."

        try:

            minimum_stock = int(
                minimum_stock_text
            )

        except ValueError:

            return "Minimum stock must be a valid number."

        if minimum_stock < 0:

            return "Minimum stock cannot be negative."

        medicine = Medicine(
            name=name,
            generic_name=generic_name or None,
            category=category or None,
            manufacturer=manufacturer or None,
            minimum_stock=minimum_stock
        )

        db.session.add(medicine)

        db.session.commit()

        return redirect(
            url_for("medicines")
        )

    return render_template(
        "add_medicine.html"
    )


# =========================================================
# EDIT MEDICINE
# =========================================================

@app.route(
    "/edit-medicine/<int:id>",
    methods=["GET", "POST"]
)
def edit_medicine(id):

    medicine = Medicine.query.get_or_404(id)

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        generic_name = request.form.get(
            "generic_name",
            ""
        ).strip()

        category = request.form.get(
            "category",
            ""
        ).strip()

        manufacturer = request.form.get(
            "manufacturer",
            ""
        ).strip()

        minimum_stock_text = request.form.get(
            "minimum_stock",
            "10"
        ).strip()

        if not name:

            return "Medicine name is required."

        try:

            minimum_stock = int(
                minimum_stock_text
            )

        except ValueError:

            return "Minimum stock must be a valid number."

        if minimum_stock < 0:

            return "Minimum stock cannot be negative."

        medicine.name = name

        medicine.generic_name = (
            generic_name or None
        )

        medicine.category = (
            category or None
        )

        medicine.manufacturer = (
            manufacturer or None
        )

        medicine.minimum_stock = (
            minimum_stock
        )

        db.session.commit()

        return redirect(
            url_for("medicines")
        )

    return render_template(
        "edit_medicine.html",
        medicine=medicine
    )


# =========================================================
# DELETE MEDICINE
# =========================================================

@app.route(
    "/delete-medicine/<int:id>"
)
def delete_medicine(id):

    medicine = Medicine.query.get_or_404(id)

    batches = MedicineBatch.query.filter_by(
        medicine_id=medicine.id
    ).all()

    for batch in batches:

        sale_items = SaleItem.query.filter_by(
            medicine_batch_id=batch.id
        ).all()

        if sale_items:

            return (
                "Cannot delete this medicine because "
                "its batch has already been used in a sale."
            )

        db.session.delete(batch)

    db.session.delete(medicine)

    db.session.commit()

    return redirect(
        url_for("medicines")
    )


# =========================================================
# STOCK
# =========================================================

@app.route("/stock")
def stock():

    all_stock = (
        MedicineBatch.query
        .order_by(MedicineBatch.id.desc())
        .all()
    )

    today = date.today()
    expiry_limit = today + timedelta(days=30)

    return render_template(
        "stock.html",
        stocks=all_stock,
        today=today,
        expiry_limit=expiry_limit
    )


# =========================================================
# ADD STOCK
# =========================================================

@app.route(
    "/add-stock",
    methods=["GET", "POST"]
)
def add_stock():

    if request.method == "POST":

        medicine_id = request.form.get(
            "medicine_id",
            ""
        ).strip()

        batch_number = request.form.get(
            "batch_number",
            ""
        ).strip()

        expiry_date_text = request.form.get(
            "expiry_date",
            ""
        ).strip()

        purchase_price_text = request.form.get(
            "purchase_price",
            ""
        ).strip()

        selling_price_text = request.form.get(
            "selling_price",
            ""
        ).strip()

        quantity_text = request.form.get(
            "quantity",
            ""
        ).strip()

        # Medicine validation
        if not medicine_id:

            return "Please select a medicine."

        try:

            medicine_id = int(
                medicine_id
            )

        except ValueError:

            return "Invalid medicine."

        medicine = Medicine.query.get(
            medicine_id
        )

        if not medicine:

            return "Selected medicine does not exist."

        # Batch validation
        if not batch_number:

            return "Batch number is required."

        # Expiry date validation
        try:

            expiry_date = datetime.strptime(
                expiry_date_text,
                "%Y-%m-%d"
            ).date()

        except ValueError:

            return "Please enter a valid expiry date."

        if expiry_date < date.today():

            return "Expiry date cannot be in the past."

        # Price validation
        try:

            purchase_price = float(
                purchase_price_text
            )

            selling_price = float(
                selling_price_text
            )

        except ValueError:

            return "Prices must be valid numbers."

        if purchase_price < 0:

            return "Purchase price cannot be negative."

        if selling_price < 0:

            return "Selling price cannot be negative."

        if selling_price < purchase_price:

            return (
                "Selling price cannot be lower "
                "than purchase price."
            )

        # Quantity validation
        try:

            quantity = int(
                quantity_text
            )

        except ValueError:

            return "Quantity must be a valid number."

        if quantity <= 0:

            return "Quantity must be greater than 0."

        stock_item = MedicineBatch(
            medicine_id=medicine_id,
            batch_number=batch_number,
            expiry_date=expiry_date,
            purchase_price=purchase_price,
            selling_price=selling_price,
            quantity=quantity
        )

        db.session.add(stock_item)

        db.session.commit()

        return redirect(
            url_for("stock")
        )

    all_medicines = Medicine.query.all()

    return render_template(
        "add_stock.html",
        medicines=all_medicines
    )


# =========================================================
# EDIT STOCK
# =========================================================

@app.route(
    "/edit-stock/<int:id>",
    methods=["GET", "POST"]
)
def edit_stock(id):

    stock = MedicineBatch.query.get_or_404(id)

    if request.method == "POST":

        medicine_id = request.form.get(
            "medicine_id",
            ""
        ).strip()

        batch_number = request.form.get(
            "batch_number",
            ""
        ).strip()

        expiry_date_text = request.form.get(
            "expiry_date",
            ""
        ).strip()

        purchase_price_text = request.form.get(
            "purchase_price",
            ""
        ).strip()

        selling_price_text = request.form.get(
            "selling_price",
            ""
        ).strip()

        quantity_text = request.form.get(
            "quantity",
            ""
        ).strip()

        # Medicine validation
        if not medicine_id:
            return "Please select a medicine."

        try:
            medicine_id = int(medicine_id)

        except ValueError:
            return "Invalid medicine."

        medicine = Medicine.query.get(medicine_id)

        if not medicine:
            return "Selected medicine does not exist."

        # Batch validation
        if not batch_number:
            return "Batch number is required."

        # Expiry date validation
        try:
            expiry_date = datetime.strptime(
                expiry_date_text,
                "%Y-%m-%d"
            ).date()

        except ValueError:
            return "Please enter a valid expiry date."

        if expiry_date < date.today():
            return "Expiry date cannot be in the past."

        # Price validation
        try:
            purchase_price = float(
                purchase_price_text
            )

            selling_price = float(
                selling_price_text
            )

        except ValueError:
            return "Prices must be valid numbers."

        if purchase_price < 0:
            return "Purchase price cannot be negative."

        if selling_price < 0:
            return "Selling price cannot be negative."

        if selling_price < purchase_price:
            return (
                "Selling price cannot be lower "
                "than purchase price."
            )

        # Quantity validation
        try:
            quantity = int(quantity_text)

        except ValueError:
            return "Quantity must be a valid number."

        if quantity < 0:
            return "Quantity cannot be negative."

        # Update stock
        stock.medicine_id = medicine_id
        stock.batch_number = batch_number
        stock.expiry_date = expiry_date
        stock.purchase_price = purchase_price
        stock.selling_price = selling_price
        stock.quantity = quantity

        db.session.commit()

        return redirect(
            url_for("stock")
        )

    all_medicines = Medicine.query.all()

    return render_template(
        "edit_stock.html",
        stock=stock,
        medicines=all_medicines
    )
    
# =========================================================
# DELETE STOCK
# =========================================================

@app.route("/delete-stock/<int:id>")
def delete_stock(id):

    stock = MedicineBatch.query.get_or_404(id)

    # Check whether this batch was already sold
    sale_items = SaleItem.query.filter_by(
        medicine_batch_id=stock.id
    ).all()

    if sale_items:
        return (
            "Cannot delete this stock because "
            "this batch has already been used in a sale."
        )

    db.session.delete(stock)

    db.session.commit()

    return redirect(
        url_for("stock")
    )

# =========================================================
# CUSTOMERS
# =========================================================

@app.route("/customers")
def customers():

    all_customers = (
        Customer.query
        .order_by(Customer.id.desc())
        .all()
    )

    return render_template(
        "customers.html",
        customers=all_customers
    )


# =========================================================
# ADD CUSTOMER
# =========================================================

@app.route(
    "/add-customer",
    methods=["GET", "POST"]
)
def add_customer():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        address = request.form.get(
            "address",
            ""
        ).strip()

        if not name:

            return "Customer name is required."

        customer = Customer(
            name=name,
            phone=phone or None,
            email=email or None,
            address=address or None
        )

        db.session.add(customer)

        db.session.commit()

        return redirect(
            url_for("customers")
        )

    return render_template(
        "add_customer.html"
    )


# =========================================================
# EDIT CUSTOMER
# =========================================================

@app.route(
    "/edit-customer/<int:id>",
    methods=["GET", "POST"]
)
def edit_customer(id):

    customer = Customer.query.get_or_404(id)

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        address = request.form.get(
            "address",
            ""
        ).strip()

        if not name:
            return "Customer name is required."

        customer.name = name
        customer.phone = phone or None
        customer.email = email or None
        customer.address = address or None

        db.session.commit()

        return redirect(
            url_for("customers")
        )

    return render_template(
        "edit_customer.html",
        customer=customer
    )
    
# =========================================================
# DELETE CUSTOMER
# =========================================================

@app.route("/delete-customer/<int:id>")
def delete_customer(id):

    customer = Customer.query.get_or_404(id)

    # Check whether customer has previous sales
    sales = Sale.query.filter_by(
        customer_id=customer.id
    ).first()

    if sales:

        return (
            "Cannot delete this customer because "
            "this customer has existing sales."
        )

    db.session.delete(customer)

    db.session.commit()

    return redirect(
        url_for("customers")
    )

# =========================================================
# SALES
# =========================================================

@app.route("/sales")
def sales():

    all_sales = (
        Sale.query
        .order_by(Sale.id.desc())
        .all()
    )

    return render_template(
        "sales.html",
        sales=all_sales
    )


# =========================================================
# NEW SALE
# =========================================================

@app.route("/new-sale")
def new_sale():

    all_customers = Customer.query.all()

    available_stock = (
        MedicineBatch.query
        .filter(
            MedicineBatch.quantity > 0
        )
        .order_by(
            MedicineBatch.expiry_date.asc()
        )
        .all()
    )

    return render_template(
        "new_sale.html",
        customers=all_customers,
        stocks=available_stock
    )


# =========================================================
# COMPLETE SALE
# =========================================================

@app.route(
    "/complete-sale",
    methods=["POST"]
)
def complete_sale():

    data = request.get_json()

    if not data:

        return {
            "success": False,
            "message": "Invalid request."
        }

    customer_id = data.get(
        "customer_id"
    )

    items = data.get(
        "items",
        []
    )

    if not items:

        return {
            "success": False,
            "message": "No medicines selected."
        }

    # Customer validation
    if customer_id:

        try:

            customer_id = int(
                customer_id
            )

        except (ValueError, TypeError):

            return {
                "success": False,
                "message": "Invalid customer."
            }

        customer = Customer.query.get(
            customer_id
        )

        if not customer:

            return {
                "success": False,
                "message": "Customer not found."
            }

    sale_items_data = []

    total_amount = 0

    # Validate all medicines first
    for item in items:

        try:

            batch_id = int(
                item["id"]
            )

            quantity = int(
                item["quantity"]
            )

        except (
            KeyError,
            ValueError,
            TypeError
        ):

            return {
                "success": False,
                "message": "Invalid medicine or quantity."
            }

        if quantity <= 0:

            return {
                "success": False,
                "message": "Quantity must be greater than 0."
            }

        stock_item = MedicineBatch.query.get(
            batch_id
        )

        if not stock_item:

            return {
                "success": False,
                "message": "Medicine batch not found."
            }

        if stock_item.quantity <= 0:

            return {
                "success": False,
                "message": (
                    f"{stock_item.medicine.name} "
                    "is out of stock."
                )
            }

        if quantity > stock_item.quantity:

            return {
                "success": False,
                "message": (
                    f"Not enough stock for "
                    f"{stock_item.medicine.name}. "
                    f"Available: "
                    f"{stock_item.quantity}"
                )
            }

        # Expired medicine check
        if stock_item.expiry_date < date.today():

            return {
                "success": False,
                "message": (
                    f"{stock_item.medicine.name} "
                    "has expired."
                )
            }

        price = stock_item.selling_price

        subtotal = price * quantity

        total_amount += subtotal

        sale_items_data.append(
            (
                stock_item,
                quantity,
                price,
                subtotal
            )
        )

    # =====================================================
    # GENERATE INVOICE NUMBER
    # =====================================================

    last_sale = (
        Sale.query
        .order_by(Sale.id.desc())
        .first()
    )

    if last_sale:

        invoice_number = (
            f"INV{last_sale.id + 1:04d}"
        )

    else:

        invoice_number = "INV0001"

    # =====================================================
    # CREATE SALE
    # =====================================================

    sale = Sale(
        invoice_number=invoice_number,
        customer_id=(
            customer_id
            if customer_id
            else None
        ),
        total_amount=total_amount
    )

    db.session.add(sale)

    db.session.flush()

    # =====================================================
    # CREATE SALE ITEMS
    # =====================================================

    for (
        stock_item,
        quantity,
        price,
        subtotal
    ) in sale_items_data:

        sale_item = SaleItem(
            sale_id=sale.id,
            medicine_batch_id=stock_item.id,
            quantity=quantity,
            selling_price=price,
            subtotal=subtotal
        )

        db.session.add(sale_item)

        # Reduce stock
        stock_item.quantity -= quantity

    db.session.commit()

    return {
        "success": True,
        "invoice": invoice_number,
        "sale_id": sale.id
    }


# =========================================================
# INVOICE
# =========================================================

@app.route("/invoice/<int:id>")
def invoice(id):

    sale = Sale.query.get_or_404(id)

    return render_template(
        "invoice.html",
        sale=sale
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)