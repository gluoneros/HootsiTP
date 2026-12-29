from flask import Blueprint, render_template

inventory = Blueprint('inventory', __name__)


@inventory.route('/add')
def add():
    return render_template('add.html')
