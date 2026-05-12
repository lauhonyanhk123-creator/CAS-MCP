#!/usr/bin/env python3
"""
Cross-Border Seller Web UI - No Installation Required!
跨境卖家Web界面 - 无需安装！

Just run: python web_app.py
Then open: http://localhost:5000 in your browser
"""

from flask import Flask, render_template, request, jsonify, abort
from flask_wtf.csrf import CSRFProtect
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Security configuration
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', os.urandom(32).hex())
app.config['WTF_CSRF_ENABLED'] = True
app.config['WTF_CSRF_TIME_LIMIT'] = 3600

# Initialize CSRF protection
csrf = CSRFProtect()
csrf.init_app(app)

# Rate limiting configuration
RATE_LIMIT = int(os.getenv('API_RATE_LIMIT', '100'))
RATE_WINDOW = int(os.getenv('API_RATE_WINDOW', '60'))

# Bilingual text support
TEXT = {
    'cn': {
        'title': '跨境卖家AI助手',
        'subtitle': '1688 + Amazon 一站式管理工具',
        'nav_home': '首页',
        'nav_profit': '利润计算',
        'nav_inventory': '库存管理',
        'nav_pricing': '价格同步',
        'nav_reviews': '评论监控',
        'welcome': '欢迎使用跨境卖家AI助手',
        'welcome_desc': '无需安装，打开浏览器即可使用！',
        'quick_actions': '快捷操作',
        'profit_calc': '真实利润计算器',
        'low_stock': '库存预警',
        'comp_price': '竞品价格分析',
        'review_alert': '评论警报',
        'enter_sku': '输入SKU',
        'enter_price': '输入售价 (USD)',
        'calculate': '计算',
        'profit_result': '利润计算结果',
        'net_profit': '净利润',
        'profit_margin': '利润率',
        'total_cost': '总成本',
        'status': '状态',
        'profitable': '✅ 盈利',
        'not_profitable': '❌ 亏损',
        'cost_breakdown': '成本明细',
        'language': '语言',
        'chinese': '中文',
        'english': 'English'
    },
    'en': {
        'title': 'Cross-Border Seller AI Assistant',
        'subtitle': 'All-in-one tool for 1688 + Amazon',
        'nav_home': 'Home',
        'nav_profit': 'Profit Calculator',
        'nav_inventory': 'Inventory',
        'nav_pricing': 'Pricing',
        'nav_reviews': 'Reviews',
        'welcome': 'Welcome to Cross-Border Seller AI Assistant',
        'welcome_desc': 'No installation needed - just open your browser!',
        'quick_actions': 'Quick Actions',
        'profit_calc': 'True Profit Calculator',
        'low_stock': 'Low Stock Alerts',
        'comp_price': 'Competitor Price Analysis',
        'review_alert': 'Review Alerts',
        'enter_sku': 'Enter SKU',
        'enter_price': 'Enter Selling Price (USD)',
        'calculate': 'Calculate',
        'profit_result': 'Profit Calculation Result',
        'net_profit': 'Net Profit',
        'profit_margin': 'Profit Margin',
        'total_cost': 'Total Cost',
        'status': 'Status',
        'profitable': '✅ Profitable',
        'not_profitable': '❌ Not Profitable',
        'cost_breakdown': 'Cost Breakdown',
        'language': 'Language',
        'chinese': '中文',
        'english': 'English'
    }
}

def get_text(lang, key):
    """Get bilingual text"""
    return TEXT.get(lang, 'cn').get(key, key)


def validate_numeric_input(value: str, default: float, min_val: float = 0, max_val: float = float('inf')) -> float:
    """Validate and sanitize numeric input from forms."""
    if value is None:
        return default
    try:
        cleaned = ''.join(c for c in value if c in '0123456789.-')
        num = float(cleaned)
        return max(min_val, min(max_val, num))
    except (ValueError, TypeError):
        return default


def validate_sku(sku: str) -> str:
    """Validate and sanitize SKU input."""
    if not sku or not isinstance(sku, str):
        return "SKU-12345"
    cleaned = sku.strip()[:100]
    return ''.join(c for c in cleaned if c.isalnum() or c in '-_')

@app.route('/')
def index():
    """Home page"""
    lang = request.args.get('lang', 'cn')
    return render_template('index.html', lang=lang, get_text=lambda key: get_text(lang, key))

@app.route('/profit', methods=['GET', 'POST'])
def profit():
    """Profit Calculator page"""
    lang = request.args.get('lang', 'cn')
    
    if request.method == 'POST':
        # Get form data with validation
        sku = validate_sku(request.form.get('sku', 'SKU-12345'))
        selling_price = validate_numeric_input(
            request.form.get('selling_price'), 
            29.99, 
            min_val=0.01, 
            max_val=1000000
        )
        cost_cny = validate_numeric_input(
            request.form.get('cost_cny'), 
            35.0, 
            min_val=0.01, 
            max_val=10000000
        )
        
        # Calculate true profit (using our existing logic)
        result = calculate_true_profit_simple(
            selling_price_usd=selling_price,
            cost_cny=cost_cny
        )
        
        return render_template('profit.html', 
                             lang=lang, 
                             get_text=lambda key: get_text(lang, key),
                             result=result,
                             sku=sku,
                             selling_price=selling_price)
    
    return render_template('profit.html', 
                         lang=lang, 
                         get_text=lambda key: get_text(lang, key),
                         result=None)

def calculate_true_profit_simple(selling_price_usd: float, cost_cny: float):
    """Simple version of true profit calculation for web UI"""
    exchange_rate = float(os.getenv('USD_CNY_EXCHANGE_RATE', '7.2'))
    cost_usd = cost_cny / exchange_rate
    
    # Calculate cost components
    shipping = float(os.getenv('DEFAULT_SHIPPING_COST_USD', '2.0'))
    referral_fee_percent = float(os.getenv('AMAZON_REFERRAL_FEE_PERCENT', '15.0')) / 100
    fba_fee = float(os.getenv('DEFAULT_FBA_FEE_USD', '3.5'))
    storage = float(os.getenv('DEFAULT_STORAGE_FEE_USD', '0.3'))
    advertising_percent = float(os.getenv('DEFAULT_ADVERTISING_PERCENT', '15.0')) / 100
    payment_fee_percent = float(os.getenv('DEFAULT_PAYMENT_FEE_PERCENT', '2.9')) / 100
    returns_percent = float(os.getenv('DEFAULT_RETURN_RATE_PERCENT', '5.0')) / 100
    customs_percent = float(os.getenv('DEFAULT_CUSTOMS_DUTY_PERCENT', '3.0')) / 100
    overhead_percent = float(os.getenv('DEFAULT_OVERHEAD_PERCENT', '5.0')) / 100
    
    referral_fee = selling_price_usd * referral_fee_percent
    advertising = selling_price_usd * advertising_percent
    payment_fee = selling_price_usd * payment_fee_percent
    returns = (cost_usd + shipping) * returns_percent
    customs = cost_usd * customs_percent
    overhead = selling_price_usd * overhead_percent
    
    total_cost = (cost_usd + shipping + referral_fee + fba_fee + storage + 
                 advertising + payment_fee + returns + customs + overhead)
    
    net_profit = selling_price_usd - total_cost
    profit_margin = (net_profit / selling_price_usd * 100) if selling_price_usd > 0 else 0
    is_profitable = net_profit > 0
    
    return {
        'selling_price_usd': selling_price_usd,
        'cost_cny': cost_cny,
        'cost_usd': round(cost_usd, 2),
        'net_profit_usd': round(net_profit, 2),
        'profit_margin_percent': round(profit_margin, 1),
        'total_cost_usd': round(total_cost, 2),
        'is_profitable': is_profitable,
        'cost_breakdown': {
            'product_cost_usd': round(cost_usd, 2),
            'shipping_to_amazon_usd': round(shipping, 2),
            'amazon_referral_fee_usd': round(referral_fee, 2),
            'fba_fulfillment_fee_usd': round(fba_fee, 2),
            'monthly_storage_fee_usd': round(storage, 2),
            'advertising_cost_usd': round(advertising, 2),
            'payment_processing_fee_usd': round(payment_fee, 2),
            'return_cost_usd': round(returns, 2),
            'customs_duty_usd': round(customs, 2),
            'overhead_usd': round(overhead, 2)
        }
    }

@app.route('/api/profit', methods=['POST'])
def api_profit():
    """API endpoint for profit calculation"""
    data = request.json
    result = calculate_true_profit_simple(
        selling_price_usd=data.get('selling_price', 29.99),
        cost_cny=data.get('cost_cny', 35.0)
    )
    return jsonify(result)

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() in ('true', '1', 'yes')
    
    print("="*60)
    print("🚀 Cross-Border Seller Web UI")
    print("跨境卖家Web界面 - 启动中...")
    print("="*60)
    print("")
    print("📱 Open your browser and go to:")
    print("   http://localhost:5000")
    print("")
    print("🌐 Language support: 中文 (Chinese) + English")
    print("")
    if debug_mode:
        print("⚠️  WARNING: Debug mode is enabled. Do not use in production!")
    print("="*60)
    
    app.run(
        host='0.0.0.0', 
        port=int(os.getenv('FLASK_PORT', '5000')), 
        debug=debug_mode
    )
