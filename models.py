
from database import db


class CoffeeShop(db.Model):
  __tablename__ = "coffee_shops"

  shop_id = db.Column(db.Integer, primary_key=True)
  name = db.Column(db.String(100), nullable=False)
  address = db.Column(db.String(255))
  neighborhood = db.Column(db.String(100))
  price_range = db.Column(db.String(10))
  has_wifi = db.Column(db.Boolean, default=False)
  study_friendly = db.Column(db.Boolean, default=False)


class DrinkCategory(db.Model):
  __tablename__ = "drink_categories"

  category_id = db.Column(db.Integer, primary_key=True)
  category_name = db.Column(db.String(50), nullable=False, unique=True)


class Visit(db.Model):
  __tablename__ = "visits"

  __table_args__ = (
    db.Index("idx_visits_visit_date", "visit_date"),
    db.Index("idx_visits_shop_id", "shop_id"),
    db.Index("idx_visits_category_id", "category_id"),
  )

  visit_id = db.Column(db.Integer, primary_key=True)
  shop_id = db.Column(
    db.Integer,
    db.ForeignKey("coffee_shops.shop_id"),
    nullable=False
  )
  category_id = db.Column(
    db.Integer,
    db.ForeignKey("drink_categories.category_id"),
    nullable=False
  )
  
  visit_date = db.Column(db.Date, nullable=False)
  drink_ordered = db.Column(db.String(100), nullable=False)
  rating = db.Column(db.Integer, nullable=False)
  amount_spent = db.Column(db.Integer, nullable=False)
  notes = db.Column(db.Text)

  shop = db.relationship("CoffeeShop")
  category = db.relationship("DrinkCategory")
