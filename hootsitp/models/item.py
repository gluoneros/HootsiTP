from sqlalchemy.dialects.postgresql import JSONB

from ..extensions import db


class Item(db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"), index=True)
    responsible_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    name = db.Column(db.String(160), nullable=False)
    price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    serial_number = db.Column(db.String(120))
    manufacturer = db.Column(db.String(120))
    description = db.Column(db.Text)
    attributes = db.Column(db.JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict)
    stock = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(30), nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True)

    category = db.relationship("Category")
    location = db.relationship("Location")
    responsible = db.relationship("User")
