import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

app = Flask(__name__)

basedir = os.path.abspath(os.path.dirname(__file__))
# 資料庫檔名維持 pomodoro_v3.db 以延續您的設定
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'pomodoro_v3.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    status = db.Column(db.Boolean, default=False)
    pomodoros = db.Column(db.Integer, default=0)
    position = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'status': self.status,
            'pomodoros': self.pomodoros,
            'position': self.position,
            'created_at': self.created_at
        }

class TimerPreset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.Integer, nullable=False) # 分鐘
    color = db.Column(db.String(20), default='#dc3545') # Hex Color
    is_break = db.Column(db.Boolean, default=False) # True=休息, False=專注

# 初始化資料庫與預設值
with app.app_context():
    db.create_all()
    if TimerPreset.query.count() == 0:
        defaults = [
            {'name': '標準專注', 'duration': 25, 'color': '#dc3545', 'is_break': False},
            {'name': '短暫休息', 'duration': 5, 'color': '#198754', 'is_break': True},
            {'name': '長休息', 'duration': 15, 'color': '#0d6efd', 'is_break': True},
            {'name': '深度工作', 'duration': 50, 'color': '#6610f2', 'is_break': False},
            {'name': '快速衝刺', 'duration': 10, 'color': '#ffc107', 'is_break': False},
        ]
        for p in defaults:
            db.session.add(TimerPreset(**p))
        db.session.commit()

# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------

@app.route('/')
def index():
    tasks = Task.query.order_by(Task.position.asc(), Task.id.asc()).all()
    presets = TimerPreset.query.all()
    # 改為使用 render_template 讀取外部檔案
    return render_template('index.html', tasks=tasks, presets=presets)

@app.route('/presets/update', methods=['POST'])
def update_presets():
    presets = TimerPreset.query.all()
    for preset in presets:
        pid = str(preset.id)
        name = request.form.get(f'name_{pid}')
        duration = request.form.get(f'duration_{pid}')
        color = request.form.get(f'color_{pid}')
        type_val = request.form.get(f'type_{pid}')
        
        if name and duration and color:
            preset.name = name
            preset.duration = int(duration)
            preset.color = color
            preset.is_break = (type_val == 'break')
            
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/tasks', methods=['POST'])
def add_task():
    title = request.form.get('title')
    if title:
        max_pos = db.session.query(func.max(Task.position)).scalar()
        new_pos = (max_pos + 1) if max_pos is not None else 0
        new_task = Task(title=title, position=new_pos)
        db.session.add(new_task)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/tasks/reorder', methods=['POST'])
def reorder_tasks():
    data = request.json
    new_order = data.get('order', [])
    for index, task_id in enumerate(new_order):
        task = Task.query.get(task_id)
        if task:
            task.position = index
    db.session.commit()
    return jsonify({'success': True})

@app.route('/tasks/<int:id>/toggle', methods=['POST'])
def toggle_task(id):
    task = Task.query.get_or_404(id)
    task.status = not task.status
    db.session.commit()
    return jsonify({'success': True, 'status': task.status})

@app.route('/tasks/<int:id>/delete')
def delete_task(id):
    task = Task.query.get_or_404(id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/tasks/<int:id>/increment', methods=['POST'])
def increment_pomodoro(id):
    task = Task.query.get_or_404(id)
    task.pomodoros += 1
    db.session.commit()
    return jsonify({'success': True, 'new_count': task.pomodoros})

# --- Debug Routes ---
@app.route('/debug/seed', methods=['POST'])
def debug_seed():
    tasks = [
        Task(title="完成 Python 作業", status=False, pomodoros=1, position=0),
        Task(title="閱讀技術文章", status=True, pomodoros=4, position=1),
        Task(title="運動 30 分鐘", status=False, pomodoros=0, position=2),
        Task(title="整理房間", status=False, pomodoros=2, position=3),
        Task(title="寫專案文件", status=False, pomodoros=0, position=4),
    ]
    for t in tasks:
        db.session.add(t)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/debug/reset', methods=['POST'])
def debug_reset():
    db.session.query(Task).delete()
    db.session.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)