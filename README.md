<p align="center"><img src="./docs/readme-banner.svg" alt="GreatKart: men's fashion store" width="100%"></p>

# GreatKart

A men's fashion online store built with Django. Customers can browse, save favourites, pay with PayPal and track their orders. Staff manage products, delivery, returns and reviews from their own console.

**Live demo:** [shopify.pythonanywhere.com](https://shopify.pythonanywhere.com/)
**Author:** [Aditya Verma](https://github.com/kr-aditya18)

> **Demo store.** No real money is taken. Payments run on a PayPal test account.

<img width="1898" height="867" alt="image" src="https://github.com/user-attachments/assets/d14221a3-a291-4e2d-bbe3-b2a21b9fcefc" />

## What you can do

**Customers**
- Browse by category, filter by price and size, sort the list
- Save products to a wishlist
- Add to cart, use a coupon code, pay with PayPal
- Follow an order from Placed to Delivered, with a tracking number
- Ask for a return within 7 days of delivery
- Leave a star rating and a review with photos (only people who bought the item)

**Staff** (at `/staff/`)
- Dashboard with sales and low-stock items
- Add, edit and remove products, with several photos each
- Move orders forward: Packed, Shipped, Out for delivery, Delivered
- Handle returns and refunds in one place
- Hide, show or delete reviews

**Good to know**
- Prices are in rupees. PayPal cannot charge in rupees, so the amount is converted to US dollars at checkout. The payment page shows the exact conversion.
- The light and dark look follows your device setting.

## Run it on your computer

**You need:** [Python 3.10 or newer](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads). No database setup is needed.

### Step 1. Get the code

```bash
git clone https://github.com/kr-aditya18/Greatkart.git
cd Greatkart
```

### Step 2. Make a private Python space

```bash
python -m venv env
```

Now turn it on:

- Windows (Command Prompt or PowerShell): `env\Scripts\activate`
- Windows (Git Bash), Mac or Linux: `source env/bin/activate` (Git Bash: `source env/Scripts/activate`)

You should see `(env)` at the start of the line.

### Step 3. Install the packages

```bash
pip install -r requirements.txt
```

### Step 4. Set up the database

```bash
python manage.py migrate
```

> **Tip:** the project includes a small sample database file, `db.sqlite3`. Running this changes that file, so Git will show it as modified. Do not commit it.

### Step 5. Add the products

```bash
python manage.py seed_catalog
```

This adds 27 products in 9 categories and downloads their photos, so it needs internet and takes a minute. If photos fail to download, run `python manage.py seed_catalog --no-images` instead. You can add photos later in the staff console.

### Step 6. Make your admin account

```bash
python manage.py make_admin you@example.com
```

Type a password when asked. It stays hidden while you type.

### Step 7. Start the store

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

### Where to go

| What | Address |
|---|---|
| The store | `http://127.0.0.1:8000/` |
| Staff console (products, orders, returns) | `http://127.0.0.1:8000/staff/login/` |
| Django admin (coupons and raw data) | `http://127.0.0.1:8000/securelogin/` |

Sign in to both with the email and password from Step 6. The address `/admin/` is a decoy page on purpose.

### Trying checkout

Payment uses PayPal's test mode. Use a PayPal **sandbox** test buyer from [developer.paypal.com](https://developer.paypal.com). A real PayPal account will not work and no real money moves.

<details>
<summary><b>Something not working?</b></summary>

- **`python` is not found:** try `python3`, or install Python and tick "Add to PATH".
- **The activation email never arrives:** by default, emails are printed in the terminal window where the server runs, not sent. Copy the activation link from there into your browser. Or skip email for new accounts: set `REQUIRE_EMAIL_VERIFICATION=0` before starting (Mac or Linux: `export REQUIRE_EMAIL_VERIFICATION=0`, Windows PowerShell: `$env:REQUIRE_EMAIL_VERIFICATION="0"`).
- **I want real emails:** set `BREVO_API_KEY` and `DEFAULT_FROM_EMAIL` (a sender you verified in Brevo) in a `.env` file. Or use Gmail by setting `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` (a Gmail app password). Check it works with `python manage.py test_email you@example.com`.
- **Check everything is fine:** run `python manage.py test`.
</details>

<details>
<summary><b>Settings you can change</b></summary>

Set these as environment variables.

| Name | What it does | Default |
|---|---|---|
| `INR_PER_USD` | Rupees per US dollar used for PayPal | 88 |
| `RETURN_WINDOW_DAYS` | Days a customer can ask for a return | 7 |
| `FREE_DELIVERY_ABOVE` | Order value (in rupees) for the free delivery message | 15000 |
| `DEMO_MODE` | Show the "no real money" bar. Use `0` to hide it | on |
| `REQUIRE_EMAIL_VERIFICATION` | Use `0` to activate new accounts without email | on |
</details>

## Tech

Django 5, SQLite (PostgreSQL if you set `DB_NAME`), custom CSS, PayPal checkout, Brevo or Gmail for email.

---

Made by [Aditya Verma](https://github.com/kr-aditya18)
