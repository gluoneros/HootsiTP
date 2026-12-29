from ..extensions import db


class Movement(db.Model):
    __tablename__ = "movements"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"))
    responsible_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    type = db.Column(db.String(20))
    event = db.Column(db.String(30))
    quantity = db.Column(db.Integer)
    status = db.Column(db.String(30))
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    item = db.relationship("Item", backref="movements")
    user = db.relationship("User", foreign_keys=[user_id])
    location = db.relationship("Location")
    responsible = db.relationship("User", foreign_keys=[responsible_id])
