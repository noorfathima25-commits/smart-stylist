class FashionStylistApp {
    constructor() {
        this.currentItem = null;
        this.categories = [];
        this.init();
    }

    async init() {
        this.bindEvents();
        await this.loadCategories();
        console.log("Fashion Stylist App initialized");
    }

    bindEvents() {
        document.getElementById('randomBtn').addEventListener('click', () => this.getRandomItem());
        document.getElementById('browseBtn').addEventListener('click', () => this.toggleCategorySelector());
        document.getElementById('getRecommendationsBtn').addEventListener('click', () => this.getRecommendations());
    }

    async loadCategories() {
        try {
            this.showLoading(true);
            console.log("Loading categories...");
            
            const response = await fetch('/api/categories');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const categories = await response.json();
            
            if (categories.error) {
                throw new Error(categories.error);
            }
            
            this.categories = categories;
            this.renderCategories(categories);
            console.log("Categories loaded successfully:", categories.length);
            
        } catch (error) {
            console.error('Error loading categories:', error);
            this.showError('Failed to load categories. Please check the console for details.');
        } finally {
            this.showLoading(false);
        }
    }

    renderCategories(categories) {
        const grid = document.getElementById('categoryGrid');
        grid.innerHTML = categories.map(category => `
            <div class="category-card" onclick="app.handleCategorySelect(${category.id})">
                <h4>${category.name}</h4>
                <p>${category.count} items</p>
            </div>
        `).join('');
    }

    toggleCategorySelector() {
        const selector = document.getElementById('categorySelector');
        const isVisible = selector.style.display === 'block';
        
        this.hideAllSections();
        
        if (!isVisible) {
            selector.style.display = 'block';
        }
    }

    hideAllSections() {
        document.getElementById('currentItem').style.display = 'none';
        document.getElementById('recommendations').style.display = 'none';
        document.getElementById('categoryItems').style.display = 'none';
        document.getElementById('categorySelector').style.display = 'none';
    }

    async handleCategorySelect(categoryId) {
        try {
            this.showLoading(true);
            console.log("Loading category items for:", categoryId);
            
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ category: categoryId })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const items = await response.json();
            
            if (items.error) {
                throw new Error(items.error);
            }
            
            this.renderCategoryItems(items, categoryId);
            
        } catch (error) {
            console.error('Error loading category items:', error);
            this.showError('Error loading items: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    renderCategoryItems(items, categoryId) {
        const categoryName = this.categories.find(cat => cat.id === categoryId)?.name || 'Category';
        
        document.getElementById('categoryItemsTitle').textContent = `${categoryName} Items`;
        document.getElementById('categoryItems').style.display = 'block';
        document.getElementById('categorySelector').style.display = 'none';
        
        const grid = document.getElementById('itemsGrid');
        grid.innerHTML = items.map(item => `
            <div class="category-item" onclick="app.handleItemSelect(${item.index})">
                <img src="${item.image}" alt="${item.category_name}">
                <p><strong>${item.category_name}</strong></p>
                <small>Item #${item.index}</small>
            </div>
        `).join('');
    }

    async handleItemSelect(itemIndex) {
        try {
            this.showLoading(true);
            
            const response = await fetch(`/api/item/${itemIndex}`);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const item = await response.json();
            
            if (item.error) {
                throw new Error(item.error);
            }
            
            this.displayCurrentItem(item);
            
        } catch (error) {
            console.error('Error selecting item:', error);
            this.showError('Error loading item: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    async getRandomItem() {
        try {
            this.showLoading(true);
            
            const response = await fetch('/api/random_item');
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const item = await response.json();
            
            if (item.error) {
                throw new Error(item.error);
            }
            
            this.displayCurrentItem(item);
            
        } catch (error) {
            console.error('Error getting random item:', error);
            this.showError('Error loading random item: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    displayCurrentItem(item) {
        this.currentItem = item;
        
        document.getElementById('currentImage').src = item.image;
        document.getElementById('currentCategory').textContent = item.category_name;
        
        const rulesText = item.styling_rules && item.styling_rules.length > 0 
            ? `Pairs well with: ${item.styling_rules.join(', ')}`
            : 'No specific styling rules defined.';
        
        document.getElementById('stylingRules').textContent = rulesText;
        
        this.hideAllSections();
        document.getElementById('currentItem').style.display = 'block';
    }

    async getRecommendations() {
        if (!this.currentItem) {
            this.showError('Please select an item first!');
            return;
        }
        
        try {
            this.showLoading(true);
            
            const response = await fetch('/api/recommend', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ item_index: this.currentItem.index })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const recommendations = await response.json();
            
            if (recommendations.error) {
                throw new Error(recommendations.error);
            }
            
            this.displayRecommendations(recommendations);
            
        } catch (error) {
            console.error('Error getting recommendations:', error);
            this.showError('Error getting recommendations: ' + error.message);
        } finally {
            this.showLoading(false);
        }
    }

    displayRecommendations(recommendations) {
        document.getElementById('stylingNotes').textContent = recommendations.styling_notes;
        
        const grid = document.getElementById('outfitGrid');
        grid.innerHTML = recommendations.suggestions.map(item => `
            <div class="outfit-item ${item.type}">
                <img src="${item.image}" alt="${item.category_name}">
                <div class="item-type">${item.type === 'input' ? 'MAIN ITEM' : 'SUGGESTION'}</div>
                <h4>${item.category_name}</h4>
                <p>Item #${item.index}</p>
            </div>
        `).join('');
        
        document.getElementById('recommendations').style.display = 'block';
    }

    showLoading(show) {
        document.getElementById('loading').style.display = show ? 'block' : 'none';
    }

    showError(message) {
        alert('Error: ' + message);
    }
}

// Initialize the app
document.addEventListener('DOMContentLoaded', () => {
    window.app = new FashionStylistApp();
});