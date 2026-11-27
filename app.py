from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from pathlib import Path

app = Flask(__name__)

# Keep SQLite. On Render, set DATABASE_PATH=/var/data/ironpulse.db
# and attach a Persistent Disk mounted at /var/data.
instance_path = Path(app.instance_path)
instance_path.mkdir(parents=True, exist_ok=True)
database_path = Path(os.environ.get('DATABASE_PATH', str(instance_path / 'ironpulse.db')))
database_path.parent.mkdir(parents=True, exist_ok=True)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'local-development-only-change-me')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + str(database_path)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# ==========================================
# 1. SQLITE DATABASE MODELS
# ==========================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    bmi = db.Column(db.Float, nullable=True)
    daily_calories = db.Column(db.Integer, nullable=True)
    water_glasses = db.Column(db.Integer, default=0)

    bmi_history = db.relationship('BMIHistory', backref='user', lazy=True, cascade="all, delete-orphan")
    calorie_history = db.relationship('CalorieHistory', backref='user', lazy=True, cascade="all, delete-orphan")
    diet_history = db.relationship('DietHistory', backref='user', lazy=True, cascade="all, delete-orphan")
    workout_logs = db.relationship('WorkoutLog', backref='user', lazy=True, cascade="all, delete-orphan")


class BMIHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    bmi_value = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)


class CalorieHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    calories = db.Column(db.Integer, nullable=False)
    goal_type = db.Column(db.String(50), nullable=True)
    date = db.Column(db.DateTime, default=datetime.now)


class DietHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    diet_type = db.Column(db.String(50), nullable=False)
    goal = db.Column(db.String(50), nullable=False)
    breakfast = db.Column(db.String(255), nullable=False)
    lunch = db.Column(db.String(255), nullable=False)
    dinner = db.Column(db.String(255), nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)


class WorkoutLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    day_focus = db.Column(db.String(100), nullable=False)
    exercises_completed = db.Column(db.String(255), nullable=False)
    duration_mins = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()


# ==========================================
# 2. DIET & WEEKLY WORKOUT DATA
# ==========================================

def generate_meal_plan(goal, diet):
    plans = {
        'vegetarian': {
            'weight_loss': [
                {'meal': 'Breakfast', 'food': 'Spinach & Banana Smoothie with Almond Milk (250 kcal)'},
                {'meal': 'Lunch', 'food': 'Grilled Paneer & Quinoa Salad with Cucumber (400 kcal)'},
                {'meal': 'Dinner', 'food': 'Moong Dal Soup with Stir-Fried Veggies (350 kcal)'}
            ],
            'weight_maintenance': [
                {'meal': 'Breakfast', 'food': 'Avocado & Tomato Multigrain Toast with Seeds (350 kcal)'},
                {'meal': 'Lunch', 'food': 'Chickpea (Chana) Salad with Olive Oil & Roti (500 kcal)'},
                {'meal': 'Dinner', 'food': 'Grilled Veggie Stir Fry with Brown Rice (450 kcal)'}
            ],
            'weight_gain': [
                {'meal': 'Breakfast', 'food': 'Oats Smoothie with Peanut Butter, Banana & Milk (500 kcal)'},
                {'meal': 'Lunch', 'food': 'Paneer Bhurji, Dal, 3 Rotis & Jeera Rice (750 kcal)'},
                {'meal': 'Dinner', 'food': 'Lentil Stew with Sweet Potatoes & Greek Yogurt (600 kcal)'}
            ]
        },
        'vegan': {
            'weight_loss': [
                {'meal': 'Breakfast', 'food': 'Chia Seed Pudding with Almond Milk & Berries (250 kcal)'},
                {'meal': 'Lunch', 'food': 'Quinoa Bowl with Chickpeas, Avocado & Lemon (400 kcal)'},
                {'meal': 'Dinner', 'food': 'Tofu & Broccoli Stir Fry with Brown Rice (350 kcal)'}
            ],
            'weight_maintenance': [
                {'meal': 'Breakfast', 'food': 'Oatmeal with Almond Butter & Sliced Banana (350 kcal)'},
                {'meal': 'Lunch', 'food': 'Red Lentil Soup with Spinach & Whole Grain Bread (500 kcal)'},
                {'meal': 'Dinner', 'food': 'Grilled Veggies with Quinoa & Tahini Dressing (450 kcal)'}
            ],
            'weight_gain': [
                {'meal': 'Breakfast', 'food': 'Soy Protein Smoothie with Peanut Butter & Oats (500 kcal)'},
                {'meal': 'Lunch', 'food': 'Tofu & Cashew Stir Fry with Jasmine Rice (750 kcal)'},
                {'meal': 'Dinner', 'food': 'Black Bean & Sweet Potato Chili with Avocado (600 kcal)'}
            ]
        },
        'non_vegetarian': {
            'weight_loss': [
                {'meal': 'Breakfast', 'food': '3 Egg White Omelette with Spinach & Tomatoes (280 kcal)'},
                {'meal': 'Lunch', 'food': 'Grilled Chicken Breast Salad with Mixed Greens (450 kcal)'},
                {'meal': 'Dinner', 'food': 'Baked Fish / Salmon with Steamed Broccoli (420 kcal)'}
            ],
            'weight_maintenance': [
                {'meal': 'Breakfast', 'food': '2 Boiled Eggs with Whole Wheat Toast & Avocado (380 kcal)'},
                {'meal': 'Lunch', 'food': 'Grilled Chicken Wrap with Sweet Potato Wedges (550 kcal)'},
                {'meal': 'Dinner', 'food': 'Garlic Herb Prawns / Chicken with Asparagus (480 kcal)'}
            ],
            'weight_gain': [
                {'meal': 'Breakfast', 'food': '4 Scrambled Eggs with Cheese, Toast & Banana (550 kcal)'},
                {'meal': 'Lunch', 'food': 'Chicken Breast Curry with Basmati Rice & Veggies (800 kcal)'},
                {'meal': 'Dinner', 'food': 'Grilled Salmon / Chicken with Roasted Potatoes (650 kcal)'}
            ]
        }
    }
    return plans.get(diet, plans['vegetarian']).get(goal, plans['vegetarian']['weight_maintenance'])


WEEKLY_WORKOUTS = {
    'Monday': {
        'focus': 'Chest & Triceps (Push Day)',
        'level': 'Beginner - Intermediate',
        'exercises': [
            {'name': 'Push-Ups (Warm-up)', 'sets': '3 sets x 12 reps', 'rest': '45 sec'},
            {'name': 'Flat Dumbbell / Bench Press', 'sets': '4 sets x 10 reps', 'rest': '60 sec'},
            {'name': 'Incline Dumbbell Flyes', 'sets': '3 sets x 12 reps', 'rest': '60 sec'},
            {'name': 'Tricep Rope Pushdowns', 'sets': '3 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Bench Dips', 'sets': '3 sets x 12 reps', 'rest': '45 sec'}
        ]
    },
    'Tuesday': {
        'focus': 'Back & Biceps (Pull Day)',
        'level': 'Beginner - Intermediate',
        'exercises': [
            {'name': 'Lat Pulldowns', 'sets': '4 sets x 10 reps', 'rest': '60 sec'},
            {'name': 'Seated Cable Rows', 'sets': '3 sets x 12 reps', 'rest': '60 sec'},
            {'name': 'Single-Arm Dumbbell Rows', 'sets': '3 sets x 10 reps', 'rest': '45 sec'},
            {'name': 'Dumbbell Bicep Curls', 'sets': '3 sets x 12 reps', 'rest': '45 sec'},
            {'name': 'Hammer Curls', 'sets': '3 sets x 12 reps', 'rest': '45 sec'}
        ]
    },
    'Wednesday': {
        'focus': 'Legs & Core Strength',
        'level': 'All Levels',
        'exercises': [
            {'name': 'Bodyweight / Barbell Squats', 'sets': '4 sets x 10 reps', 'rest': '90 sec'},
            {'name': 'Walking Lunges', 'sets': '3 sets x 12 reps/leg', 'rest': '60 sec'},
            {'name': 'Leg Press Machine', 'sets': '3 sets x 12 reps', 'rest': '60 sec'},
            {'name': 'Standing Calf Raises', 'sets': '4 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Plank Hold', 'sets': '3 sets x 45 sec', 'rest': '45 sec'}
        ]
    },
    'Thursday': {
        'focus': 'Shoulders & Abs',
        'level': 'Beginner - Intermediate',
        'exercises': [
            {'name': 'Overhead Dumbbell Shoulder Press', 'sets': '4 sets x 10 reps', 'rest': '60 sec'},
            {'name': 'Dumbbell Lateral Raises', 'sets': '3 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Front Raises', 'sets': '3 sets x 12 reps', 'rest': '45 sec'},
            {'name': 'Hanging Knee Raises / Crunches', 'sets': '3 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Russian Twists', 'sets': '3 sets x 20 reps', 'rest': '45 sec'}
        ]
    },
    'Friday': {
        'focus': 'Full Body HIIT & Cardio Burn',
        'level': 'All Levels',
        'exercises': [
            {'name': 'Treadmill Jog / Jumping Jacks', 'sets': '5 mins warm-up', 'rest': '30 sec'},
            {'name': 'Burpees', 'sets': '3 sets x 12 reps', 'rest': '45 sec'},
            {'name': 'Mountain Climbers', 'sets': '3 sets x 30 sec', 'rest': '30 sec'},
            {'name': 'Kettlebell Swings', 'sets': '3 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Cycling / Rowing Machine', 'sets': '15 mins moderate pace', 'rest': 'None'}
        ]
    },
    'Saturday': {
        'focus': 'Functional Conditioning & Mobility',
        'level': 'Beginner Friendly',
        'exercises': [
            {'name': 'Farmer Walk with Dumbbells', 'sets': '3 sets x 40 meters', 'rest': '60 sec'},
            {'name': 'Box Step-Ups', 'sets': '3 sets x 12 reps', 'rest': '45 sec'},
            {'name': 'Face Pulls (Posture)', 'sets': '3 sets x 15 reps', 'rest': '45 sec'},
            {'name': 'Full Body Stretching', 'sets': '15 mins', 'rest': 'None'}
        ]
    },
    'Sunday': {
        'focus': 'Active Rest & Recovery',
        'level': 'Recovery',
        'exercises': [
            {'name': 'Light Outdoor Walk (8,000 steps)', 'sets': '30-45 mins', 'rest': 'None'},
            {'name': 'Light Yoga & Deep Breathing', 'sets': '15 mins', 'rest': 'None'},
            {'name': 'Hydration & Weekly Meal Prep', 'sets': 'All Day', 'rest': 'None'}
        ]
    }
}


# ==========================================
# 3. APPLICATION ROUTES
# ==========================================

@app.route('/')
@login_required
def home():
    latest_bmi = BMIHistory.query.filter_by(user_id=current_user.id).order_by(BMIHistory.date.desc()).first()
    latest_calories = CalorieHistory.query.filter_by(user_id=current_user.id).order_by(CalorieHistory.date.desc()).first()
    latest_diet = DietHistory.query.filter_by(user_id=current_user.id).order_by(DietHistory.date.desc()).first()
    latest_workout = WorkoutLog.query.filter_by(user_id=current_user.id).order_by(WorkoutLog.date.desc()).first()

    today_name = datetime.now().strftime('%A')
    todays_workout = WEEKLY_WORKOUTS.get(today_name, WEEKLY_WORKOUTS['Monday'])

    return render_template(
        'home.html',
        latest_bmi=latest_bmi,
        latest_calories=latest_calories,
        latest_diet=latest_diet,
        latest_workout=latest_workout,
        today_name=today_name,
        todays_workout=todays_workout
    )


@app.route('/update_water/<action>')
@login_required
def update_water(action):
    if action == 'add':
        current_user.water_glasses = (current_user.water_glasses or 0) + 1
    elif action == 'reset':
        current_user.water_glasses = 0
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/workout_planner', methods=['GET', 'POST'])
@login_required
def workout_planner():
    today_name = datetime.now().strftime('%A')
    selected_day = request.args.get('day', today_name)
    if selected_day not in WEEKLY_WORKOUTS:
        selected_day = 'Monday'

    if request.method == 'POST':
        day_focus = request.form.get('day_focus')
        duration_mins = int(request.form.get('duration_mins', 45))
        completed_list = request.form.getlist('completed_exercises')

        if not completed_list:
            flash('Please check at least one exercise before logging your workout!', 'danger')
            return redirect(url_for('workout_planner', day=selected_day))

        summary = ", ".join(completed_list)
        new_log = WorkoutLog(
            user_id=current_user.id,
            day_focus=day_focus,
            exercises_completed=summary,
            duration_mins=duration_mins
        )
        db.session.add(new_log)
        db.session.commit()
        flash(f'Logged "{day_focus}" ({duration_mins} mins) to your history!', 'success')
        return redirect(url_for('previous_data'))

    workout_data = WEEKLY_WORKOUTS[selected_day]
    return render_template(
        'workout_planner.html',
        weekly_workouts=WEEKLY_WORKOUTS,
        selected_day=selected_day,
        workout_data=workout_data
    )


@app.route('/bmi_calculator', methods=['GET', 'POST'])
@login_required
def bmi_calculator():
    bmi_result = None
    bmi_category = None

    if request.method == 'POST':
        try:
            weight = float(request.form['weight'])
            height_cm = float(request.form['height'])

            if weight <= 0 or height_cm <= 0:
                flash('Please enter positive numbers for weight and height.', 'danger')
                return redirect(url_for('bmi_calculator'))

            height_m = height_cm / 100.0
            bmi = round(weight / (height_m * height_m), 2)

            if bmi < 18.5:
                category = "Underweight"
            elif 18.5 <= bmi < 24.9:
                category = "Normal Weight"
            elif 25 <= bmi < 29.9:
                category = "Overweight"
            else:
                category = "Obese"

            current_user.bmi = bmi
            record = BMIHistory(user_id=current_user.id, bmi_value=bmi, category=category)
            db.session.add(record)
            db.session.commit()

            bmi_result = bmi
            bmi_category = category
            flash(f'BMI Calculated: {bmi} ({category}) - Saved to history!', 'success')
        except ValueError:
            flash('Invalid input! Please enter valid numbers.', 'danger')

    return render_template('bmi_calculator.html', bmi_result=bmi_result, bmi_category=bmi_category)


@app.route('/calorie_calculator', methods=['GET', 'POST'])
@login_required
def calorie_calculator():
    tdee_result = None

    if request.method == 'POST':
        try:
            age = int(request.form['age'])
            weight = float(request.form['weight'])
            height = float(request.form['height'])
            gender = request.form['gender']
            activity = float(request.form['activity'])

            if gender == 'male':
                bmr = 10 * weight + 6.25 * height - 5 * age + 5
            else:
                bmr = 10 * weight + 6.25 * height - 5 * age - 161

            tdee = round(bmr * activity)
            current_user.daily_calories = tdee

            record = CalorieHistory(user_id=current_user.id, calories=tdee, goal_type="Daily Maintenance (TDEE)")
            db.session.add(record)
            db.session.commit()

            tdee_result = tdee
            flash(f'Your daily calorie target is {tdee} kcal/day!', 'success')
        except ValueError:
            flash('Please fill all fields with valid numbers.', 'danger')

    return render_template('calorie_calculator.html', tdee_result=tdee_result)


@app.route('/diet_planner', methods=['GET', 'POST'])
@login_required
def diet_planner():
    meal_plan = None
    selected_diet = None
    selected_goal = None

    if request.method == 'POST':
        goal = request.form.get('goal')
        diet = request.form.get('diet')

        meal_plan = generate_meal_plan(goal, diet)
        selected_diet = diet.replace('_', ' ').title()
        selected_goal = goal.replace('_', ' ').title()

        diet_record = DietHistory(
            user_id=current_user.id,
            diet_type=selected_diet,
            goal=selected_goal,
            breakfast=meal_plan[0]['food'],
            lunch=meal_plan[1]['food'],
            dinner=meal_plan[2]['food']
        )
        db.session.add(diet_record)
        db.session.commit()
        flash('Personalized diet plan generated and saved to your history!', 'success')

    return render_template(
        'diet_planner.html',
        meal_plan=meal_plan,
        selected_diet=selected_diet,
        selected_goal=selected_goal
    )


@app.route('/previous_data')
@login_required
def previous_data():
    bmi_records = BMIHistory.query.filter_by(user_id=current_user.id).order_by(BMIHistory.date.desc()).all()
    calorie_records = CalorieHistory.query.filter_by(user_id=current_user.id).order_by(CalorieHistory.date.desc()).all()
    diet_records = DietHistory.query.filter_by(user_id=current_user.id).order_by(DietHistory.date.desc()).all()
    workout_records = WorkoutLog.query.filter_by(user_id=current_user.id).order_by(WorkoutLog.date.desc()).all()

    return render_template(
        'previous_data.html',
        bmi_records=bmi_records,
        calorie_records=calorie_records,
        diet_records=diet_records,
        workout_records=workout_records
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if len(username) < 3 or len(password) < 4:
            flash('Username must be at least 3 chars and password at least 4 chars.', 'danger')
            return redirect(url_for('register'))

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already taken. Please choose another one.', 'danger')
        else:
            hashed_password = generate_password_hash(password)
            new_user = User(username=username, password=hashed_password)
            db.session.add(new_user)
            db.session.commit()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False)
