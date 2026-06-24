"""
Smart Calculator - Main Flask Application
Advanced AI-Powered Smart Calculator with RAG
"""

import os
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_file
from flask_login import LoginManager, login_required, current_user, login_user, logout_user
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect
from backend.database import db, User, Calculation, Favorite
from backend.auth import auth_bp
from backend.calculator import Calculator
from backend.ai_assistant import AIAssistant
from backend.rag_engine import RAGEngine
from backend.report_generator import ReportGenerator

# ─── App Factory ─────────────────────────────────────────────────────────────

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'smart-calc-secret-key-2024-offline-ai')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///smart_calculator.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['WTF_CSRF_ENABLED'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

    # Extensions
    db.init_app(app)
    csrf = CSRFProtect(app)
    CORS(app, supports_credentials=True)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')

    # Initialize services (lazy)
    calculator = Calculator()
    ai_assistant = AIAssistant()
    rag_engine = RAGEngine()
    report_gen = ReportGenerator()

    # ─── Page Routes ─────────────────────────────────────────────────────────

    @app.route('/')
    def landing():
        return render_template('landing.html')

    @app.route('/dashboard')
    @login_required
    def dashboard():
        # Fetch stats for dashboard
        total_calcs = Calculation.query.filter_by(user_id=current_user.id).count()
        today = datetime.utcnow().date()
        today_calcs = Calculation.query.filter(
            Calculation.user_id == current_user.id,
            db.func.date(Calculation.created_at) == today
        ).count()
        recent = Calculation.query.filter_by(user_id=current_user.id)\
                    .order_by(Calculation.created_at.desc()).limit(10).all()
        favorites = Favorite.query.filter_by(user_id=current_user.id).limit(5).all()
        
        # Weekly activity
        weekly = []
        for i in range(7):
            day = today - timedelta(days=6-i)
            count = Calculation.query.filter(
                Calculation.user_id == current_user.id,
                db.func.date(Calculation.created_at) == day
            ).count()
            weekly.append({'date': day.strftime('%a'), 'count': count})

        return render_template('dashboard.html',
            total_calcs=total_calcs,
            today_calcs=today_calcs,
            recent=recent,
            favorites=favorites,
            weekly=json.dumps(weekly)
        )

    @app.route('/calculator')
    @login_required
    def calculator_page():
        return render_template('calculator.html')

    @app.route('/learning')
    @login_required
    def learning():
        return render_template('learning.html')

    # ─── API: Calculator ──────────────────────────────────────────────────────

    @app.route('/api/calculate', methods=['POST'])
    @login_required
    def api_calculate():
        try:
            data = request.get_json()
            if not data or 'expression' not in data:
                return jsonify({'error': 'No expression provided'}), 400

            expr = str(data.get('expression', '')).strip()[:2000]  # Input validation
            mode = str(data.get('mode', 'basic'))
            options = data.get('options', {})

            result = calculator.calculate(expr, mode, options)

            # Save to history
            if result.get('success'):
                calc = Calculation(
                    user_id=current_user.id,
                    expression=expr,
                    result=str(result.get('result', '')),
                    mode=mode,
                    steps=json.dumps(result.get('steps', []))
                )
                db.session.add(calc)
                db.session.commit()
                result['calc_id'] = calc.id

            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/solve', methods=['POST'])
    @login_required
    def api_solve():
        try:
            data = request.get_json()
            equation = str(data.get('equation', '')).strip()[:1000]
            solver_type = str(data.get('type', 'linear'))
            variables = data.get('variables', ['x'])
            result = calculator.solve_equation(equation, solver_type, variables)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/matrix', methods=['POST'])
    @login_required
    def api_matrix():
        try:
            data = request.get_json()
            operation = str(data.get('operation', 'det'))
            matrices = data.get('matrices', [])
            result = calculator.matrix_operation(operation, matrices)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/statistics', methods=['POST'])
    @login_required
    def api_statistics():
        try:
            data = request.get_json()
            dataset = data.get('data', [])
            operation = str(data.get('operation', 'summary'))
            result = calculator.statistical_analysis(dataset, operation)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/financial', methods=['POST'])
    @login_required
    def api_financial():
        try:
            data = request.get_json()
            calc_type = str(data.get('type', 'emi'))
            params = data.get('params', {})
            result = calculator.financial_calculate(calc_type, params)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/units/convert', methods=['POST'])
    @login_required
    def api_units():
        try:
            data = request.get_json()
            value = float(data.get('value', 0))
            from_unit = str(data.get('from', ''))
            to_unit = str(data.get('to', ''))
            category = str(data.get('category', ''))
            result = calculator.unit_convert(value, from_unit, to_unit, category)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/graph', methods=['POST'])
    @login_required
    def api_graph():
        try:
            data = request.get_json()
            functions = data.get('functions', [])
            x_range = data.get('x_range', [-10, 10])
            graph_type = str(data.get('type', '2d'))
            result = calculator.generate_graph_data(functions, x_range, graph_type)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/baseconvert', methods=['POST'])
    @login_required
    def api_baseconvert():
        try:
            data = request.get_json()
            value = str(data.get('value', '0'))
            from_base = int(data.get('from_base', 10))
            result = calculator.base_convert(value, from_base)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    # ─── API: AI Assistant ────────────────────────────────────────────────────

    @app.route('/api/ai/explain', methods=['POST'])
    @login_required
    def api_ai_explain():
        try:
            data = request.get_json()
            expression = str(data.get('expression', '')).strip()[:2000]
            result_val = str(data.get('result', '')).strip()[:500]
            mode = str(data.get('mode', 'basic'))
            explanation = ai_assistant.explain_calculation(expression, result_val, mode)
            return jsonify(explanation)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/ai/chat', methods=['POST'])
    @login_required
    def api_ai_chat():
        try:
            data = request.get_json()
            message = str(data.get('message', '')).strip()[:1000]
            history = data.get('history', [])[:20]
            response = ai_assistant.chat(message, history)
            return jsonify(response)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/ai/formula_suggest', methods=['POST'])
    @login_required
    def api_formula_suggest():
        try:
            data = request.get_json()
            context = str(data.get('context', '')).strip()[:500]
            suggestions = ai_assistant.suggest_formulas(context)
            return jsonify(suggestions)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    # ─── API: RAG ─────────────────────────────────────────────────────────────

    @app.route('/api/rag/search', methods=['POST'])
    @login_required
    def api_rag_search():
        try:
            data = request.get_json()
            query = str(data.get('query', '')).strip()[:500]
            n_results = min(int(data.get('n_results', 5)), 10)
            results = rag_engine.search(query, n_results)
            return jsonify(results)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    @app.route('/api/rag/ask', methods=['POST'])
    @login_required
    def api_rag_ask():
        try:
            data = request.get_json()
            question = str(data.get('question', '')).strip()[:1000]
            answer = rag_engine.ask(question)
            return jsonify(answer)
        except Exception as e:
            return jsonify({'error': str(e), 'success': False}), 500

    # ─── API: History & Favorites ─────────────────────────────────────────────

    @app.route('/api/history', methods=['GET'])
    @login_required
    def api_history():
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '').strip()[:200]
        query = Calculation.query.filter_by(user_id=current_user.id)
        if search:
            query = query.filter(Calculation.expression.contains(search))
        calcs = query.order_by(Calculation.created_at.desc()).paginate(page=page, per_page=20)
        return jsonify({
            'items': [c.to_dict() for c in calcs.items],
            'total': calcs.total,
            'pages': calcs.pages,
            'current_page': page
        })

    @app.route('/api/history/<int:calc_id>', methods=['DELETE'])
    @login_required
    def api_delete_history(calc_id):
        calc = Calculation.query.filter_by(id=calc_id, user_id=current_user.id).first_or_404()
        db.session.delete(calc)
        db.session.commit()
        return jsonify({'success': True})

    @app.route('/api/favorites', methods=['GET'])
    @login_required
    def api_favorites_list():
        favs = Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.created_at.desc()).all()
        return jsonify({'items': [f.to_dict() for f in favs]})

    @app.route('/api/favorites', methods=['POST'])
    @login_required
    def api_favorites_add():
        data = request.get_json()
        name = str(data.get('name', '')).strip()[:200]
        expression = str(data.get('expression', '')).strip()[:1000]
        result = str(data.get('result', '')).strip()[:500]
        if not name or not expression:
            return jsonify({'error': 'Name and expression required'}), 400
        fav = Favorite(user_id=current_user.id, name=name, expression=expression, result=result)
        db.session.add(fav)
        db.session.commit()
        return jsonify({'success': True, 'id': fav.id})

    @app.route('/api/favorites/<int:fav_id>', methods=['DELETE'])
    @login_required
    def api_favorites_delete(fav_id):
        fav = Favorite.query.filter_by(id=fav_id, user_id=current_user.id).first_or_404()
        db.session.delete(fav)
        db.session.commit()
        return jsonify({'success': True})

    # ─── API: Report Generation ───────────────────────────────────────────────

    @app.route('/api/report/generate', methods=['POST'])
    @login_required
    def api_generate_report():
        try:
            data = request.get_json()
            calc_ids = data.get('calc_ids', [])[:50]
            include_graphs = data.get('include_graphs', True)
            calculations = []
            for cid in calc_ids:
                c = Calculation.query.filter_by(id=cid, user_id=current_user.id).first()
                if c:
                    calculations.append(c.to_dict())
            pdf_path = report_gen.generate(current_user, calculations, include_graphs)
            return send_file(pdf_path, as_attachment=True, download_name='smart_calc_report.pdf',
                           mimetype='application/pdf')
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ─── API: Dashboard Analytics ─────────────────────────────────────────────

    @app.route('/api/analytics', methods=['GET'])
    @login_required
    def api_analytics():
        total = Calculation.query.filter_by(user_id=current_user.id).count()
        by_mode = db.session.query(
            Calculation.mode, db.func.count(Calculation.id)
        ).filter_by(user_id=current_user.id).group_by(Calculation.mode).all()
        return jsonify({
            'total': total,
            'by_mode': {mode: count for mode, count in by_mode}
        })

    # ─── Error Handlers ───────────────────────────────────────────────────────

    @app.errorhandler(404)
    def not_found(e):
        return render_template('landing.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({'error': 'Forbidden'}), 403

    return app


# ─── App Initialization ───────────────────────────────────────────────────────

app = create_app()

with app.app_context():
    db.create_all()
    # Initialize RAG knowledge base on first run
    try:
        from backend.knowledge_base import initialize_knowledge_base
        initialize_knowledge_base()
    except Exception as e:
        print(f"[RAG] Knowledge base initialization skipped: {e}")

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(debug=True, host='0.0.0.0', port=port)
