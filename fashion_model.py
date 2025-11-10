import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from skimage.feature import hog
import os
from sklearn.neighbors import NearestNeighbors
import urllib.request
import gzip
from PIL import Image
import base64
import io
import time

class FashionStylist:
    def __init__(self, data_path="data"):
        self.CATEGORY_NAMES = [
            'T-shirt/top', 'Trouser', 'Pullover', 'Dress', 'Coat', 
            'Sandal', 'Shirt', 'Sneaker', 'Bag', 'Ankle boot'
        ]
        
        self.STYLING_RULES = {
            0: [1, 5, 7, 9], 2: [1, 5, 7, 9], 6: [1, 5, 7, 9],
            1: [0, 2, 6, 5, 7, 9],
            3: [4, 5, 7, 9],
            4: [0, 1, 2, 6],
            5: [0, 1, 2, 6, 8], 7: [0, 1, 2, 6, 8], 8: [0, 1, 2, 6, 4], 9: [0, 1, 2, 6, 4]
        }
        
        self.data_path = data_path
        self.X_raw = None
        self.y = None
        self.X_features = None
        self.nn_model = None
        
        try:
            self.load_data()
            self.train_model()
            print("✅ FashionStylist initialized successfully!")
        except Exception as e:
            print(f"❌ Error initializing FashionStylist: {e}")
            raise

    def download_fashion_mnist(self):
        """Download Fashion MNIST dataset if it doesn't exist."""
        base_url = "http://fashion-mnist.s3-website.eu-central-1.amazonaws.com/"
        files = [
            'train-images-idx3-ubyte.gz',
            'train-labels-idx1-ubyte.gz', 
            't10k-images-idx3-ubyte.gz',
            't10k-labels-idx1-ubyte.gz'
        ]
        
        os.makedirs(self.data_path, exist_ok=True)
        
        for file in files:
            file_path = os.path.join(self.data_path, file)
            if not os.path.exists(file_path):
                print(f"📥 Downloading {file}...")
                url = base_url + file
                try:
                    urllib.request.urlretrieve(url, file_path)
                    print(f"✅ Downloaded {file}")
                    time.sleep(1)  # Be nice to the server
                except Exception as e:
                    print(f"❌ Failed to download {file}: {e}")
                    raise
            else:
                print(f"✅ Already exists: {file}")

    def load_mnist(self, kind='train'):
        """Load Fashion MNIST data from downloaded gz files."""
        if kind == 'train':
            images_path = os.path.join(self.data_path, 'train-images-idx3-ubyte.gz')
            labels_path = os.path.join(self.data_path, 'train-labels-idx1-ubyte.gz')
        else:
            images_path = os.path.join(self.data_path, 't10k-images-idx3-ubyte.gz')
            labels_path = os.path.join(self.data_path, 't10k-labels-idx1-ubyte.gz')

        # Check if files exist
        if not os.path.exists(images_path) or not os.path.exists(labels_path):
            raise FileNotFoundError(f"MNIST files not found in {self.data_path}")

        print(f"📖 Loading {kind} data...")
        
        with gzip.open(labels_path, 'rb') as lbpath:
            labels = np.frombuffer(lbpath.read(), dtype=np.uint8, offset=8)
        
        with gzip.open(images_path, 'rb') as imgpath:
            images = np.frombuffer(imgpath.read(), dtype=np.uint8, offset=16).reshape(len(labels), 28, 28)
        
        print(f"✅ Loaded {len(images)} {kind} images")
        return images, labels

    def extract_hog_features(self, images, sample_size=3000):
        """Extract HOG features from images."""
        if sample_size is not None:
            images = images[:sample_size]
            print(f"🔧 Using sample size: {sample_size}")
        
        hog_features = []
        print("🎨 Extracting HOG features...")
        
        for i, image in enumerate(images):
            if i % 1000 == 0 and i > 0:
                print(f"   Processed {i} images...")
            try:
                features = hog(image, orientations=9, pixels_per_cell=(4, 4), 
                              cells_per_block=(1, 1), transform_sqrt=True, feature_vector=True)
                hog_features.append(features)
            except Exception as e:
                print(f"⚠️  Error processing image {i}: {e}")
                continue
        
        print(f"✅ HOG feature extraction complete: {len(hog_features)} features")
        return np.array(hog_features)

    def load_data(self):
        """Load and prepare the dataset."""
        print("📊 Loading Fashion MNIST data...")
        self.download_fashion_mnist()
        
        X_train_raw, y_train = self.load_mnist('train')
        X_test_raw, y_test = self.load_mnist('test')
        
        # Use smaller dataset for web app performance
        SAMPLE_SIZE = 3000
        
        X_train_raw = X_train_raw[:SAMPLE_SIZE]
        y_train = y_train[:SAMPLE_SIZE]
        X_test_raw = X_test_raw[:SAMPLE_SIZE//2]
        y_test = y_test[:SAMPLE_SIZE//2]
        
        self.X_raw = np.concatenate((X_train_raw, X_test_raw), axis=0)
        self.y = np.concatenate((y_train, y_test), axis=0)
        self.X_raw = self.X_raw / 255.0
        
        print(f"✅ Successfully loaded {len(self.X_raw)} items")
        print(f"📈 Label distribution: {dict(zip(*np.unique(self.y, return_counts=True)))}")

    def train_model(self):
        """Train the recommendation model."""
        print("🤖 Training recommendation model...")
        
        # Extract features
        self.X_features = self.extract_hog_features(self.X_raw)
        
        # Train nearest neighbors model
        self.nn_model = NearestNeighbors(n_neighbors=100, algorithm='auto', metric='cosine')
        self.nn_model.fit(self.X_features)
        
        print("✅ Model training complete")

    def image_to_base64(self, image_array):
        """Convert numpy image array to base64 string for web display."""
        try:
            # Upscale image for better display
            pil_img = Image.fromarray((image_array * 255).astype(np.uint8))
            upscaled = pil_img.resize((150, 150), Image.Resampling.LANCZOS)
            
            # Convert to base64
            buffered = io.BytesIO()
            upscaled.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            return f"data:image/png;base64,{img_str}"
        except Exception as e:
            print(f"⚠️  Error converting image to base64: {e}")
            # Return a placeholder image
            return "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTUwIiBoZWlnaHQ9IjE1MCIgdmlld0JveD0iMCAwIDE1MCAxNTAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIxNTAiIGhlaWdodD0iMTUwIiBmaWxsPSIjRjNGNEY2Ii8+Cjx0ZXh0IHg9Ijc1IiB5PSI3NSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9IkFyaWFsIiBmb250LXNpemU9IjE0IiBmaWxsPSIjOUI5QjlCIj5JbWFnZSBFcnJvcjwvdGV4dD4KPC9zdmc+"

    def get_random_item(self):
        """Get a random fashion item."""
        if self.X_raw is None or len(self.X_raw) == 0:
            raise ValueError("No data loaded")
            
        idx = np.random.randint(0, len(self.X_raw))
        return {
            'index': int(idx),
            'category': int(self.y[idx]),
            'category_name': self.CATEGORY_NAMES[self.y[idx]],
            'image': self.image_to_base64(self.X_raw[idx]),
            'styling_rules': [self.CATEGORY_NAMES[i] for i in self.STYLING_RULES.get(self.y[idx], [])]
        }

    def get_recommendations(self, item_index):
        """Get outfit recommendations for an item."""
        if item_index >= len(self.X_raw):
            return {'error': 'Invalid item index'}
        
        input_label = self.y[item_index]
        target_labels = self.STYLING_RULES.get(input_label, [])
        
        # Find similar items
        input_feature = self.X_features[item_index].reshape(1, -1)
        
        try:
            distances, neighbor_indices = self.nn_model.kneighbors(input_feature, n_neighbors=100)
        except:
            neighbor_indices = self.nn_model.kneighbors(input_feature, n_neighbors=100, return_distance=False)
        
        neighbor_indices = neighbor_indices.flatten()
        
        suggestions = [{
            'index': int(item_index),
            'category': int(input_label),
            'category_name': self.CATEGORY_NAMES[input_label],
            'image': self.image_to_base64(self.X_raw[item_index]),
            'type': 'input'
        }]
        
        found_categories = []
        
        for idx in neighbor_indices:
            if idx == item_index:
                continue
                
            neighbor_label = self.y[idx]
            
            if neighbor_label in target_labels and neighbor_label not in found_categories:
                suggestions.append({
                    'index': int(idx),
                    'category': int(neighbor_label),
                    'category_name': self.CATEGORY_NAMES[neighbor_label],
                    'image': self.image_to_base64(self.X_raw[idx]),
                    'type': 'suggestion'
                })
                found_categories.append(neighbor_label)
                
                if len(suggestions) >= 4:  # Input + 3 suggestions
                    break
        
        return {
            'input_item': self.CATEGORY_NAMES[input_label],
            'suggestions': suggestions,
            'styling_notes': f"Based on fashion rules, {self.CATEGORY_NAMES[input_label]} pairs well with: {', '.join([self.CATEGORY_NAMES[i] for i in target_labels])}"
        }

    def get_items_by_category(self, category):
        """Get all items from a specific category."""
        if category < 0 or category >= len(self.CATEGORY_NAMES):
            return []
        
        indices = np.where(self.y == category)[0]
        items = []
        
        # Get up to 20 random items from this category for variety
        if len(indices) > 20:
            selected_indices = np.random.choice(indices, 20, replace=False)
        else:
            selected_indices = indices
        
        for idx in selected_indices:
            items.append({
                'index': int(idx),
                'category': int(category),
                'category_name': self.CATEGORY_NAMES[category],
                'image': self.image_to_base64(self.X_raw[idx]),
                'styling_rules': [self.CATEGORY_NAMES[i] for i in self.STYLING_RULES.get(category, [])]
            })
        
        return items

    def get_categories(self):
        """Get all available categories."""
        if self.y is None:
            return []
            
        return [
            {'id': i, 'name': name, 'count': int(np.sum(self.y == i))}
            for i, name in enumerate(self.CATEGORY_NAMES)
        ]