from sqlalchemy.exc import IntegrityError
from flask import Flask, flash, render_template, request, redirect, url_for,session
import random
from models import db, User, Slider, Feature, AdvancedFeature, HeroSection, TrialSection, InfoBox
import os
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash,generate_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
db.init_app(app)

@app.route('/')
def home():
    slides = Slider.query.filter_by(active=True).order_by(Slider.order).all()
    features = Feature.query.filter_by(active=True).order_by(Feature.order).limit(6).all()
    advanced_features = AdvancedFeature.query.filter_by(active=True).order_by(AdvancedFeature.order).all()
    hero_section = HeroSection.query.filter_by(active=True).first()
    trial_section = TrialSection.query.filter_by(active=True).first()
    info_box = InfoBox.query.filter_by(active=True).first()
    
    return render_template('index.html', 
                         slides=slides, 
                         features=features, 
                         advanced_features=advanced_features,
                         hero_section=hero_section,
                         trial_section=trial_section,
                         info_box=info_box)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password) 
        
        new_user = User(username=username, email=email, password=hashed_password)
        db.session.add(new_user)
        
        try:
            db.session.commit()
            session['username'] = username
            flash("Signup successful!", "success")
            return redirect(url_for('home'))

        except IntegrityError as e:
            db.session.rollback()
            if 'UNIQUE constraint failed: user.email' in str(e):
                flash("This email is already registered.", "danger")
            elif 'UNIQUE constraint failed: user.username' in str(e):
                flash("This username is already taken.", "danger")
            else:
                flash("An unexpected database error occurred.", "danger")
            return redirect(url_for('signup'))
        
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['username'] = username
            session['is_admin'] = user.admin == 1  # Admin bilgisini session'a ekle
            flash("Login successful!", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid username or password.", "danger")
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('is_admin', None)  # Admin bilgisini de temizle
    return redirect(url_for('home'))

def is_admin():
    """Kullanıcının admin olup olmadığını kontrol eder"""
    if 'username' not in session:
        return False
    user = User.query.filter_by(username=session['username']).first()
    return user and user.admin == 1

@app.route('/admin')
def admin():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    # İstatistikler için veri toplama
    slider_count = Slider.query.filter_by(active=True).count()
    feature_count = Feature.query.filter_by(active=True).count()
    advanced_feature_count = AdvancedFeature.query.filter_by(active=True).count()
    user_count = User.query.count()
    
    return render_template('admin.html', 
                         slider_count=slider_count,
                         feature_count=feature_count,
                         advanced_feature_count=advanced_feature_count,
                         user_count=user_count)

@app.route('/admin/slider', methods=['GET', 'POST'])
def admin_slider():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        try:
            # Her slide için güncelleme yap
            for i in range(1, 4):  # 3 slide için
                title = request.form.get(f'slide{i}_title')
                
                # Mevcut slide'ı bul veya yeni oluştur
                slide = Slider.query.filter_by(order=i).first()
                if not slide:
                    slide = Slider(order=i, image_url=f'images/slide{i}.jpg', title=title or f'Slide {i}', active=True)
                    db.session.add(slide)
                else:
                    slide.title = title
                
                # Resim yükleme işlemi
                if f'slide{i}_image' in request.files:
                    file = request.files[f'slide{i}_image']
                    if file and file.filename != '':
                        # static/images klasörünün var olduğundan emin ol
                        upload_folder = os.path.join(app.static_folder, 'images')
                        if not os.path.exists(upload_folder):
                            os.makedirs(upload_folder)
                        
                        filename = secure_filename(f'slide{i}.jpg')
                        filepath = os.path.join(upload_folder, filename)
                        file.save(filepath)
                        slide.image_url = f'images/{filename}'
            
            db.session.commit()
            flash("Slider successfully updated!", "success")
            return redirect(url_for('admin_slider'))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating slider: {str(e)}", "danger")
            return redirect(url_for('admin_slider'))
    
    # Mevcut slider'ları al, yoksa varsayılan oluştur
    slides = Slider.query.order_by(Slider.order).all()
    if not slides:
        # Varsayılan slider'lar oluştur
        default_slides = [
            {'order': 1, 'title': 'Dijital Güvenlikte Yeni Dönem', 'image_url': 'images/slide1.jpg'},
            {'order': 2, 'title': 'Kolay ve Hızlı Kullanım', 'image_url': 'images/slide2.jpg'},
            {'order': 3, 'title': '7/24 Destek Hizmeti', 'image_url': 'images/slide3.jpg'}
        ]
        for slide_data in default_slides:
            slide = Slider(**slide_data, active=True)
            db.session.add(slide)
        db.session.commit()
        slides = Slider.query.order_by(Slider.order).all()
    
    return render_template('admin_slider.html', slides=slides)

@app.route('/admin/slider/add', methods=['POST'])
def admin_slider_add():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        title = request.form.get('new_title')
        order = int(request.form.get('new_order'))
        active = 'new_active' in request.form
        
        # Resim yükleme
        if 'new_image' in request.files:
            file = request.files['new_image']
            if file and file.filename != '':
                upload_folder = os.path.join(app.static_folder, 'images')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = secure_filename(file.filename)
                filepath = os.path.join(upload_folder, filename)
                file.save(filepath)
                
                # Yeni slider oluştur
                new_slider = Slider(
                    title=title,
                    image_url=f'images/{filename}',
                    order=order,
                    active=active
                )
                db.session.add(new_slider)
                db.session.commit()
                
                flash("Yeni slider başarıyla eklendi!", "success")
            else:
                flash("Lütfen bir resim seçin!", "danger")
        else:
            flash("Resim yüklenemedi!", "danger")
            
    except Exception as e:
        db.session.rollback()
        flash(f"Slider eklenirken hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_slider'))

@app.route('/admin/slider/update', methods=['POST'])
def admin_slider_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        slides = Slider.query.all()
        for i, slide in enumerate(slides, 1):
            slide_id = request.form.get(f'slide_id_{i}')
            if slide_id and int(slide_id) == slide.id:
                slide.title = request.form.get(f'slide_title_{i}')
                slide.active = f'slide_active_{i}' in request.form
                
                # Resim güncelleme
                if f'slide_image_{i}' in request.files:
                    file = request.files[f'slide_image_{i}']
                    if file and file.filename != '':
                        upload_folder = os.path.join(app.static_folder, 'images')
                        filename = secure_filename(file.filename)
                        filepath = os.path.join(upload_folder, filename)
                        file.save(filepath)
                        slide.image_url = f'images/{filename}'
        
        db.session.commit()
        flash("Slider'lar başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_slider'))

@app.route('/features')
def features():
    features = Feature.query.filter_by(active=True).order_by(Feature.order).all()
    return render_template('features.html', features=features)

@app.route('/admin/features')
def admin_features():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    features = Feature.query.order_by(Feature.order).all()
    return render_template('admin_features.html', features=features)

@app.route('/admin/features/add', methods=['POST'])
def admin_features_add():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        title = request.form.get('new_title')
        description = request.form.get('new_description')
        order = int(request.form.get('new_order'))
        active = 'new_active' in request.form
        
        # İkon yükleme
        if 'new_icon' in request.files:
            file = request.files['new_icon']
            if file and file.filename != '':
                upload_folder = os.path.join(app.static_folder, 'images')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = secure_filename(file.filename)
                filepath = os.path.join(upload_folder, filename)
                file.save(filepath)
                
                new_feature = Feature(
                    title=title,
                    description=description,
                    icon_url=f'images/{filename}',
                    order=order,
                    active=active
                )
                db.session.add(new_feature)
                db.session.commit()
                
                flash("Yeni özellik başarıyla eklendi!", "success")
            else:
                flash("Lütfen bir ikon seçin!", "danger")
        else:
            flash("İkon yüklenemedi!", "danger")
            
    except Exception as e:
        db.session.rollback()
        flash(f"Özellik eklenirken hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_features'))

@app.route('/admin/features/update', methods=['POST'])
def admin_features_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        features = Feature.query.all()
        for i, feature in enumerate(features, 1):
            feature_id = request.form.get(f'feature_id_{i}')
            if feature_id and int(feature_id) == feature.id:
                feature.title = request.form.get(f'feature_title_{i}')
                feature.description = request.form.get(f'feature_description_{i}')
                feature.order = int(request.form.get(f'feature_order_{i}'))
                feature.active = f'feature_active_{i}' in request.form
                
                # İkon güncelleme
                if f'feature_icon_{i}' in request.files:
                    file = request.files[f'feature_icon_{i}']
                    if file and file.filename != '':
                        upload_folder = os.path.join(app.static_folder, 'images')
                        filename = secure_filename(file.filename)
                        filepath = os.path.join(upload_folder, filename)
                        file.save(filepath)
                        feature.icon_url = f'images/{filename}'
        
        db.session.commit()
        flash("Özellikler başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_features'))

@app.route('/admin/advanced-features')
def admin_advanced_features():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    advanced_features = AdvancedFeature.query.order_by(AdvancedFeature.order).all()
    return render_template('admin_advanced_features.html', advanced_features=advanced_features)

@app.route('/admin/advanced-features/add', methods=['POST'])
def admin_advanced_features_add():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        title = request.form.get('new_title')
        description = request.form.get('new_description')
        order = int(request.form.get('new_order'))
        active = 'new_active' in request.form
        
        new_advanced_feature = AdvancedFeature(
            title=title,
            description=description,
            order=order,
            active=active
        )
        db.session.add(new_advanced_feature)
        db.session.commit()
        
        flash("Yeni gelişmiş özellik başarıyla eklendi!", "success")
            
    except Exception as e:
        db.session.rollback()
        flash(f"Gelişmiş özellik eklenirken hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_advanced_features'))

@app.route('/admin/advanced-features/update', methods=['POST'])
def admin_advanced_features_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        advanced_features = AdvancedFeature.query.all()
        for i, advanced_feature in enumerate(advanced_features, 1):
            advanced_feature_id = request.form.get(f'advanced_feature_id_{i}')
            if advanced_feature_id and int(advanced_feature_id) == advanced_feature.id:
                advanced_feature.title = request.form.get(f'advanced_feature_title_{i}')
                advanced_feature.description = request.form.get(f'advanced_feature_description_{i}')
                advanced_feature.order = int(request.form.get(f'advanced_feature_order_{i}'))
                advanced_feature.active = f'advanced_feature_active_{i}' in request.form
        
        db.session.commit()
        flash("Gelişmiş özellikler başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_advanced_features'))

# Hero Section Yönetimi
@app.route('/admin/hero-section')
def admin_hero_section():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    hero_section = HeroSection.query.first()
    return render_template('admin_hero_section.html', hero_section=hero_section)

@app.route('/admin/hero-section/update', methods=['POST'])
def admin_hero_section_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        hero_section = HeroSection.query.first()
        
        if not hero_section:
            hero_section = HeroSection()
            db.session.add(hero_section)
        
        hero_section.title = request.form.get('title')
        hero_section.subtitle = request.form.get('subtitle')
        hero_section.description = request.form.get('description')
        hero_section.button_text = request.form.get('button_text')
        hero_section.button_link = request.form.get('button_link')
        hero_section.active = 'active' in request.form
        
        # Background image güncelleme
        if 'background_image' in request.files:
            file = request.files['background_image']
            if file and file.filename != '':
                upload_folder = os.path.join(app.static_folder, 'images')
                filename = secure_filename(file.filename)
                filepath = os.path.join(upload_folder, filename)
                file.save(filepath)
                hero_section.background_image = f'images/{filename}'
        
        db.session.commit()
        flash("Hero section başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_hero_section'))

# Trial Section Yönetimi
@app.route('/admin/trial-section')
def admin_trial_section():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    trial_section = TrialSection.query.first()
    return render_template('admin_trial_section.html', trial_section=trial_section)

@app.route('/admin/trial-section/update', methods=['POST'])
def admin_trial_section_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        trial_section = TrialSection.query.first()
        
        if not trial_section:
            trial_section = TrialSection()
            db.session.add(trial_section)
        
        trial_section.title = request.form.get('title')
        trial_section.subtitle = request.form.get('subtitle')
        trial_section.highlight_text = request.form.get('highlight_text')
        trial_section.card_title = request.form.get('card_title')
        trial_section.card_features = request.form.get('card_features')
        trial_section.active = 'active' in request.form
        
        db.session.commit()
        flash("Trial section başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_trial_section'))

# Info Box Yönetimi
@app.route('/admin/info-box')
def admin_info_box():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    info_box = InfoBox.query.first()
    return render_template('admin_info_box.html', info_box=info_box)

@app.route('/admin/info-box/update', methods=['POST'])
def admin_info_box_update():
    if not is_admin():
        flash("Bu sayfaya erişim yetkiniz yok!", "danger")
        return redirect(url_for('home'))
    
    try:
        info_box = InfoBox.query.first()
        
        if not info_box:
            info_box = InfoBox()
            db.session.add(info_box)
        
        info_box.content = request.form.get('content')
        info_box.active = 'active' in request.form
        
        db.session.commit()
        flash("Info box başarıyla güncellendi!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Güncelleme sırasında hata oluştu: {str(e)}", "danger")
    
    return redirect(url_for('admin_info_box'))

def create_default_content():
    """Varsayılan içerikleri oluştur"""
    # Hero Section
    if HeroSection.query.count() == 0:
        hero = HeroSection(
            title="Folsec File Security & Access Management",
            subtitle="Güvenli Dosya Yönetimi",
            description="Kurumsal dosya güvenliği ve erişim yönetimi için kapsamlı çözümler.",
            button_text="Ücretsiz Deneyin",
            button_link="#trial",
            active=True
        )
        db.session.add(hero)
    
    # Trial Section
    if TrialSection.query.count() == 0:
        trial = TrialSection(
            title="Try Free For",
            subtitle="Request Folsec Online Demo",
            highlight_text="30 Days",
            card_title="Best File Server Management Solution",
            card_features="Easy Management,Secure Access,Real-time Monitoring",
            active=True
        )
        db.session.add(trial)
    
    # Info Box
    if InfoBox.query.count() == 0:
        info = InfoBox(
            content='The Folsec GDPR law provides for the regular control, management and reporting of the competences in the common sharing areas in accordance with Article 3 <strong>"Technical measures related to personal data security"</strong>',
            active=True
        )
        db.session.add(info)
    
    db.session.commit()

def create_default_features():
    """Varsayılan özellikleri oluştur"""
    if Feature.query.count() == 0:
        default_features = [
            {
                'title': 'NTFS Permissions Management',
                'description': 'Report and manage to which folders a user is entitled.',
                'icon_url': 'images/ntfs-icon.png',
                'order': 1
            },
            {
                'title': 'File Access Management',
                'description': 'You can report file accesses in sharing fields.',
                'icon_url': 'images/file-access-icon.png',
                'order': 2
            },
            {
                'title': 'File Type Management',
                'description': 'You can analyze and report file types of folders.',
                'icon_url': 'images/file-type-icon.png',
                'order': 3
            }
        ]
        
        for feature_data in default_features:
            feature = Feature(**feature_data, active=True)
            db.session.add(feature)
        
        db.session.commit()

def create_default_advanced_features():
    """Varsayılan gelişmiş özellikleri oluştur"""
    if AdvancedFeature.query.count() == 0:
        default_advanced_features = [
            {
                'title': 'File Access Management',
                'description': 'Manage user access permissions, control authorization processes.',
                'order': 1
            },
            {
                'title': 'Data Security & Audit',
                'description': 'Monitor file access, track user activities.',
                'order': 2
            }
        ]
        
        for advanced_feature_data in default_advanced_features:
            advanced_feature = AdvancedFeature(**advanced_feature_data, active=True)
            db.session.add(advanced_feature)
        
        db.session.commit()

@app.errorhandler(IntegrityError)
def handle_integrity_error(error):
    flash("Database integrity error occurred", "danger")
    return redirect(url_for('signup'))

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            print("Veritabanı tabloları oluşturuldu")
            
            # Varsayılan verileri oluştur
            create_default_features()
            create_default_advanced_features()
            create_default_content()
            
            print("Varsayılan veriler oluşturuldu")
            
        except Exception as e:
            print(f"Veritabanı hatası: {e}")
        
        upload_folder = os.path.join(app.static_folder, 'images')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
    
    app.run(debug=True)