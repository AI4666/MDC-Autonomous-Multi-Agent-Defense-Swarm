import os
import glob
import numpy as np
from PIL import Image

def load_dataset(path="data/vision/objects/*.png", size=24, return_filenames=False):
    """
    Loads synthetic object images, converts to grayscale, resizes, and normalizes.
    
    Args:
        path (str): Glob path pattern to search for PNG images.
        size (int): Spatial dimensions (size x size) for image resizing.
        return_filenames (bool): If True, also returns the list of file paths.
        
    Returns:
        X (np.ndarray): Flattened feature matrix of shape (N, size * size).
        y (np.ndarray): Integer label vector of shape (N,).
        label_map (dict): Mapping from class name to integer label.
        files (list, optional): List of loaded file paths if return_filenames=True.
    """
    # Normalize glob path for cross-platform compatibility
    normalized_path = os.path.normpath(path)
    files = sorted(glob.glob(path) or glob.glob(normalized_path))
    
    # Fallback to current directory path resolution if run from different root
    if not files:
        cur_dir = os.path.dirname(os.path.abspath(__file__))
        alt_path = os.path.join(cur_dir, path)
        files = sorted(glob.glob(alt_path))

    X, y, loaded_files = [], [], []
    label_map = {"package": 0, "person": 1, "door": 2}
    
    for f in files:
        # Cross-platform filename parsing
        base_name = os.path.basename(f)
        cls = base_name.split("_")[0]
        if cls not in label_map:
            continue
            
        img = Image.open(f).convert("L").resize((size, size))
        arr = np.asarray(img, dtype=np.float32) / 255.0
        X.append(arr.flatten())
        y.append(label_map[cls])
        loaded_files.append(f)
        
    X_arr = np.array(X, dtype=np.float32)
    y_arr = np.array(y, dtype=np.int64)
    
    if return_filenames:
        return X_arr, y_arr, label_map, loaded_files
    return X_arr, y_arr, label_map

def augment_image_array(img_2d):
    """
    Applies stochastic data augmentation to a 2D image array (size x size):
    - Random horizontal flip
    - Small translation/shift (±1-2 pixels)
    - Subtle Gaussian noise
    - Slight brightness/contrast scaling
    """
    augmented = img_2d.copy()
    
    # Random horizontal flip (50% probability)
    if np.random.rand() > 0.5:
        augmented = np.fliplr(augmented)
        
    # Small translation (shift)
    shift_y = np.random.randint(-1, 2)
    shift_x = np.random.randint(-1, 2)
    augmented = np.roll(augmented, shift_y, axis=0)
    augmented = np.roll(augmented, shift_x, axis=1)
    
    # Subtle Gaussian sensor noise
    noise = np.random.normal(0, 0.02, augmented.shape)
    augmented = augmented + noise
    
    # Random brightness scaling
    scale = np.random.uniform(0.9, 1.1)
    augmented = augmented * scale
    
    return np.clip(augmented, 0.0, 1.0)
