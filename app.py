from flask import Flask, render_template, request, jsonify, send_from_directory
import numpy as np
import os
import json
from fashion_model import FashionStylist

app = Flask(__name__, static_folder='static', template_folder='templates')

# Initialize the fashion stylist model
print("Initializing Fashion Stylist...")
stylist = FashionStylist()
print("Fashion Stylist initialized successfully!")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

@app.route('/api/random_item')
def get_random_item():
    """Get a random fashion item from the dataset"""
    try:
        item_data = stylist.get_random_item()
        return jsonify(item_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recommend', methods=['POST'])
def get_recommendations():
    """Get outfit recommendations for a given item"""
    try:
        data = request.json
        item_index = data.get('item_index')
        
        if item_index is None:
            return jsonify({'error': 'No item index provided'}), 400
        
        recommendations = stylist.get_recommendations(int(item_index))
        return jsonify(recommendations)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search_items():
    """Search for items by category"""
    try:
        data = request.json
        category = data.get('category')
        
        if category is None:
            return jsonify({'error': 'No category provided'}), 400
        
        items = stylist.get_items_by_category(int(category))
        return jsonify(items)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/categories')
def get_categories():
    """Get all available categories"""
    try:
        categories = stylist.get_categories()
        return jsonify(categories)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/item/<int:item_index>')
def get_item(item_index):
    """Get specific item by index"""
    try:
        if item_index >= len(stylist.X_raw):
            return jsonify({'error': 'Invalid item index'}), 400
        
        item_data = {
            'index': int(item_index),
            'category': int(stylist.y[item_index]),
            'category_name': stylist.CATEGORY_NAMES[stylist.y[item_index]],
            'image': stylist.image_to_base64(stylist.X_raw[item_index]),
            'styling_rules': [stylist.CATEGORY_NAMES[i] for i in stylist.STYLING_RULES.get(stylist.y[item_index], [])]
        }
        return jsonify(item_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'items_loaded': len(stylist.X_raw)})

if __name__ == '__main__':
    print("Starting Fashion Stylist Server...")
    print("Access the application at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)