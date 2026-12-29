from ..extensions import db


class Location(db.Model):
    __tablename__ = "locations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    area = db.Column(db.String(120))
    description = db.Column(db.Text)
    active = db.Column(db.Boolean, nullable=False, default=True)


class Category(db.Model):
    __tablename__ = "categories"
    __table_args__ = (db.CheckConstraint("kind IN ('mercancia', 'enser')", name="ck_categories_kind"),)

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    kind = db.Column(db.String(20), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    fields = db.relationship("CategoryField", back_populates="category", cascade="all, delete-orphan")


class CategoryField(db.Model):
    __tablename__ = "category_fields"
    __table_args__ = (db.UniqueConstraint("category_id", "key", name="uq_category_fields_category_key"),)

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    key = db.Column(db.String(80), nullable=False)
    label = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    required = db.Column(db.Boolean, nullable=False, default=False)
    options = db.Column(db.JSON)
    active = db.Column(db.Boolean, nullable=False, default=True)
    category = db.relationship("Category", back_populates="fields")
