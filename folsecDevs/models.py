from flask import Flask


from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    admin = db.Column(db.Integer, default=0)  # 0: normal user, 1: admin

    def __repr__(self):
        return f'<User {self.username}>'
class Slider(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    image_url = db.Column(db.String(200), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    active = db.Column(db.Boolean, default=True)
class Feature(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    icon_url = db.Column(db.String(200), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Feature {self.title}>'
class AdvancedFeature(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    order = db.Column(db.Integer, nullable=False)
    active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<AdvancedFeature {self.title}>'
class HeroSection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=False)
    button_text = db.Column(db.String(100), nullable=False)
    button_link = db.Column(db.String(200), nullable=False)
    background_image = db.Column(db.String(200), nullable=True)
    active = db.Column(db.Boolean, default=True)

class TrialSection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(300), nullable=False)
    highlight_text = db.Column(db.String(100), nullable=False)
    card_title = db.Column(db.String(200), nullable=False)
    card_features = db.Column(db.Text, nullable=False)
    active = db.Column(db.Boolean, default=True)

class InfoBox(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    active = db.Column(db.Boolean, default=True)