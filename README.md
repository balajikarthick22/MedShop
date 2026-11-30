# MedShop – Medical Shop Management System

A web-based Medical Shop Management System built using Flask and PostgreSQL to simplify medicine, inventory, customer, and sales management.

## Live Demo

**Live Application:** https://medshop-mik2.onrender.com

## Features

- **Dashboard:** View total medicines, stock, sales, and low-stock alerts.
- **Medicine Management:** Add, edit, view, and delete medicine details.
- **Stock Management:** Manage medicine batches, quantities, prices, and expiry dates.
- **Customer Management:** Maintain customer information.
- **Sales Management:** Process sales, calculate totals, and generate invoices.
- **Expiry Tracking:** Identify medicines approaching their expiry dates.
- **Stock Validation:** Prevent sales when stock is insufficient or medicines have expired.

## Technologies Used

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL, SQLAlchemy |
| Deployment | Render |
| Version Control | Git, GitHub |

## Screenshots

Add screenshots of your application here.

Example:
- Dashboard
- Medicine Management
- Stock Management
- Sales and Invoice

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/balajikarthick22/MedShop.git
cd MedShop
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the database

Set the `DATABASE_URL` environment variable to your PostgreSQL connection URL.

For local development, the application uses SQLite by default if `DATABASE_URL` is not configured.

### 6. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Deployment

The application is deployed on Render and connected to a PostgreSQL database.

## Future Enhancements

- User authentication and role-based access.
- Advanced sales and inventory reports.
- Automated low-stock notifications.
- Export invoices and reports as PDF.

## Author

**Balaji Karthik**

GitHub: https://github.com/balajikarthick22

## License

This project is available for educational and portfolio purposes.
