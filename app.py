import logging
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
from decimal import Decimal, InvalidOperation
from sqlalchemy import func, text

from database import db
from models import CoffeeShop, DrinkCategory, Visit

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///coffee_passport.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ECHO"] = False
app.config["SECRET_KEY"] = "coffee-passport-secret"

db.init_app(app)

# Custom SQL logging
@event.listens_for(Engine, "before_cursor_execute")
def log_sql(conn, cursor, statement, parameters, context, executemany):
  if not statement.strip().upper().startswith("PRAGMA"):
    print("\n" + "=" * 60)
    print("SQL QUERY")
    print("=" * 60)
    print(statement)

    if parameters:
      print("\nPARAMETERS:")
      print(parameters)

    print("=" * 60 + "\n")

def initialize_database():
  with app.app_context():
    db.create_all()

    if CoffeeShop.query.count() == 0:
      shops = [
        CoffeeShop(
          name="Greyhouse Coffee & Supply Co.",
          address="100 Northwestern Ave, West Lafayette, IN 47906"
        ),
        CoffeeShop(
          name="Leaps Coffee",
          address="201 Grant St, West Lafayette, IN 47906"
        ),
        CoffeeShop(
          name="Indie Coffee Roasters",
          address="1501 Mitch Daniels Blvd, West Lafayette, IN 47906"
        ),
        CoffeeShop(
          name="Vienna Espresso Bar & Bakery",
          address="208 South St, West Lafayette, IN 47906"
        ),
        CoffeeShop(
          name="Cafe Literato",
          address="1920 Northwestern Ave, West Lafayette, IN 47906"
        )
      ]
      db.session.add_all(shops)

    if DrinkCategory.query.count() == 0:
      categories = [
        DrinkCategory(category_name="Latte"),
        DrinkCategory(category_name="Matcha"),
        DrinkCategory(category_name="Cold Brew"),
        DrinkCategory(category_name="Cappuccino"),
        DrinkCategory(category_name="Espresso"),
        DrinkCategory(category_name="Tea"),
        DrinkCategory(category_name="Other")
      ]
      db.session.add_all(categories)

    db.session.commit()


@app.route("/")
def home():
  return redirect(url_for("visits"))


@app.route("/visits")
def visits():
  all_visits = Visit.query.order_by(
    Visit.visit_date.desc()
  ).all()

  return render_template("visits.html", visits=all_visits)


@app.route("/visits/add", methods=["GET", "POST"])
def add_visit():
  if request.method == "POST":
    shop_id = request.form.get("shop_id")
    category_id = request.form.get("category_id")
    drink_ordered = request.form.get("drink_ordered", "").strip()
    visit_date = request.form.get("visit_date")
    rating = request.form.get("rating")
    amount_spent = request.form.get("amount_spent")
    notes = request.form.get("notes", "").strip()

    try:
      date_value = datetime.strptime(
        visit_date, "%Y-%m-%d"
      ).date()

      rating_value = int(rating)

      amount_value = Decimal(amount_spent)

      if amount_value < 0:
        raise ValueError("Amount cannot be negative.")

      if not amount_value.is_finite():
        raise ValueError("Enter a valid amount.")

      cents = int(amount_value * 100)

      if rating_value < 1 or rating_value > 5:
        raise ValueError("Rating must be between 1 and 5.")

      if not drink_ordered:
        raise ValueError("Please enter the drink you ordered.")

      shop = db.session.get(CoffeeShop, int(shop_id))
      category = db.session.get(
        DrinkCategory, int(category_id)
      )

      if shop is None or category is None:
        raise ValueError("Please select a valid shop and category.")

      new_visit = Visit(
        shop_id=shop.shop_id,
        category_id=category.category_id,
        drink_ordered=drink_ordered,
        visit_date=date_value,
        rating=rating_value,
        amount_spent=cents,
        notes=notes
      )

      db.session.add(new_visit)
      db.session.commit()

      flash("Your visit was added successfully!")
      return redirect(url_for("visits"))

    except (ValueError, TypeError, InvalidOperation):
      flash("Please check your entries and try again.")
      db.session.rollback()

    except SQLAlchemyError:
      db.session.rollback()
      flash("A database error occurred. Please try again.")

  shops = CoffeeShop.query.order_by(CoffeeShop.name).all()
  categories = DrinkCategory.query.order_by(
    DrinkCategory.category_name
  ).all()

  return render_template(
    "add_visit.html",
    shops=shops,
    categories=categories
  )


@app.route("/visits/edit/<int:visit_id>", methods=["GET", "POST"])
def edit_visit(visit_id):
  visit = db.get_or_404(Visit, visit_id)

  if request.method == "POST":
    try:
      shop_id = int(request.form.get("shop_id"))
      category_id = int(request.form.get("category_id"))
      rating = int(request.form.get("rating"))
      date_value = datetime.strptime(
        request.form.get("visit_date"), "%Y-%m-%d"
      ).date()
      amount = Decimal(request.form.get("amount_spent"))

      drink = request.form.get("drink_ordered", "").strip()
      notes = request.form.get("notes", "").strip()

      shop = db.session.get(CoffeeShop, shop_id)
      category = db.session.get(DrinkCategory, category_id)

      if shop is None or category is None:
        raise ValueError("Invalid shop or drink category.")

      if not drink:
        raise ValueError("Please enter a drink.")

      if rating < 1 or rating > 5:
        raise ValueError("Rating must be between 1 and 5.")

      if not amount.is_finite() or amount < 0:
        raise ValueError("Enter a valid amount.")

      visit.shop_id = shop_id
      visit.category_id = category_id
      visit.drink_ordered = drink
      visit.visit_date = date_value
      visit.rating = rating
      visit.amount_spent = int(amount * 100)
      visit.notes = notes

      db.session.commit()
      flash("Visit updated successfully!")
      return redirect(url_for("visits"))

    except (ValueError, TypeError, InvalidOperation):
      db.session.rollback()
      flash("Please check your entries and try again.")

    except SQLAlchemyError:
      db.session.rollback()
      flash("A database error occurred. Please try again.")

  shops = CoffeeShop.query.order_by(CoffeeShop.name).all()
  categories = DrinkCategory.query.order_by(
    DrinkCategory.category_name
  ).all()

  return render_template(
    "edit_visit.html",
    visit=visit,
    shops=shops,
    categories=categories
  )


@app.route("/visits/delete/<int:visit_id>", methods=["POST"])
def delete_visit(visit_id):
  visit = db.get_or_404(Visit, visit_id)

  try:
    db.session.delete(visit)
    db.session.commit()
    flash("Visit deleted successfully!")
  except SQLAlchemyError:
    db.session.rollback()
    flash("A database error occurred. Please try again.")
  return redirect(url_for("visits"))



@app.route("/reports")
def reports():
  start_date = request.args.get("start_date", "")
  end_date = request.args.get("end_date", "")
  shop_id = request.args.get("shop_id", "")
  category_id = request.args.get("category_id", "")
  min_rating = request.args.get("min_rating", "")

  query = Visit.query.join(CoffeeShop).join(DrinkCategory)

  try:
    if start_date:
      start_value = datetime.strptime(
        start_date, "%Y-%m-%d"
      ).date()
      query = query.filter(Visit.visit_date >= start_value)

    if end_date:
      end_value = datetime.strptime(
        end_date, "%Y-%m-%d"
      ).date()
      query = query.filter(Visit.visit_date <= end_value)

    if shop_id:
      query = query.filter(Visit.shop_id == int(shop_id))

    if category_id:
      query = query.filter(
        Visit.category_id == int(category_id)
      )

    if min_rating:
      rating_value = int(min_rating)
      if rating_value < 1 or rating_value > 5:
        raise ValueError("Invalid rating")
      query = query.filter(Visit.rating >= rating_value)

    if start_date and end_date and start_value > end_value:
      raise ValueError("Start date must be before end date.")

  except ValueError:
    flash("One or more filters are invalid. Please try again.")
    return redirect(url_for("reports"))

  # Overall statistics for the filtered visits
  stats = query.with_entities(
    func.count(Visit.visit_id),
    func.avg(Visit.rating),
    func.sum(Visit.amount_spent)
  ).first()

  total_visits = stats[0] or 0
  average_rating = stats[1] or 0
  total_spent = stats[2] or 0

  if total_visits > 0:
    average_spent = total_spent / total_visits
  else:
    average_spent = 0

  # Number of visits at each coffee shop
  shop_stats = query.with_entities(
    CoffeeShop.name,
    func.count(Visit.visit_id)
  ).group_by(CoffeeShop.shop_id, CoffeeShop.name).all()

  # Number of visits in each drink category
  category_stats = query.with_entities(
    DrinkCategory.category_name,
    func.count(Visit.visit_id)
  ).group_by(
    DrinkCategory.category_id,
    DrinkCategory.category_name
  ).all()

  # Individual visits matching the filters
  filtered_visits = query.order_by(
    Visit.visit_date.desc()
  ).all()

  shops = CoffeeShop.query.order_by(CoffeeShop.name).all()
  categories = DrinkCategory.query.order_by(
    DrinkCategory.category_name
  ).all()

  return render_template(
    "reports.html",
    total_visits=total_visits,
    average_rating=average_rating,
    total_spent=total_spent,
    average_spent=average_spent,
    shop_stats=shop_stats,
    category_stats=category_stats,
    visits=filtered_visits,
    shops=shops,
    categories=categories,
    start_date=start_date,
    end_date=end_date,
    selected_shop=shop_id,
    selected_category=category_id,
    min_rating=min_rating
  )


if __name__ == "__main__":
  initialize_database()
  app.run(debug=True)
