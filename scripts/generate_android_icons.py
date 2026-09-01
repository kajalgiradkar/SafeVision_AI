import os
from PIL import Image, ImageDraw, ImageFilter

SOURCE_IMAGE = r"C:\Users\Kajal\.gemini\antigravity-ide\brain\504b0b1f-6fd7-4478-a03f-6c48e865bbde\safevision_app_icon_1787995516404.jpg"
RES_DIR = r"c:\Users\Kajal\Desktop\SafeVisionAI\android\app\src\main\res"

DENSITIES = {
    "mipmap-mdpi": {"legacy": 48, "foreground": 108},
    "mipmap-hdpi": {"legacy": 72, "foreground": 162},
    "mipmap-xhdpi": {"legacy": 96, "foreground": 216},
    "mipmap-xxhdpi": {"legacy": 144, "foreground": 324},
    "mipmap-xxxhdpi": {"legacy": 192, "foreground": 432},
}

def make_circular(img):
    """Applies a smooth circular alpha mask for round icons."""
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, img.size[0] - 1, img.size[1] - 1), fill=255)
    
    result = img.convert("RGBA").copy()
    result.putalpha(mask)
    return result

def make_adaptive_foreground(src_img, target_size):
    """
    Creates an Android adaptive icon foreground.
    In Android adaptive icons (108dp x 108dp), the safe zone is the central 72dp (66.7%).
    We scale the main icon to ~72% and place it centered on a transparent canvas.
    """
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    
    # Scale icon so the shield sits perfectly within the safe zone
    icon_scale = 0.76
    inner_size = int(target_size * icon_scale)
    resized_icon = src_img.resize((inner_size, inner_size), Image.Resampling.LANCZOS).convert("RGBA")
    
    # Circular mask with soft edge for the floating shield
    mask = Image.new("L", (inner_size, inner_size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, inner_size - 1, inner_size - 1), fill=255)
    resized_icon.putalpha(mask)
    
    offset = ((target_size - inner_size) // 2, (target_size - inner_size) // 2)
    canvas.paste(resized_icon, offset, resized_icon)
    return canvas

def main():
    if not os.path.exists(SOURCE_IMAGE):
        raise FileNotFoundError(f"Source image not found: {SOURCE_IMAGE}")
        
    src = Image.open(SOURCE_IMAGE).convert("RGBA")
    print(f"Loaded master image: {src.size}")
    
    # 1. Save master high-resolution PNG
    drawable_dir = os.path.join(RES_DIR, "drawable")
    os.makedirs(drawable_dir, exist_ok=True)
    master_path = os.path.join(drawable_dir, "ic_launcher_master.png")
    src.save(master_path, format="PNG", optimize=True)
    print(f"Saved master image to {master_path}")
    
    # 2. Process each mipmap density
    for folder, sizes in DENSITIES.items():
        folder_path = os.path.join(RES_DIR, folder)
        os.makedirs(folder_path, exist_ok=True)
        
        # Remove old webp files to prevent name collision with png
        for old_file in ["ic_launcher.webp", "ic_launcher_round.webp"]:
            old_path = os.path.join(folder_path, old_file)
            if os.path.exists(old_path):
                os.remove(old_path)
                print(f"Removed obsolete: {old_path}")
                
        # Legacy square icon
        legacy_size = sizes["legacy"]
        square_img = src.resize((legacy_size, legacy_size), Image.Resampling.LANCZOS)
        square_path = os.path.join(folder_path, "ic_launcher.png")
        square_img.save(square_path, format="PNG", optimize=True)
        
        # Legacy round icon
        round_img = make_circular(square_img)
        round_path = os.path.join(folder_path, "ic_launcher_round.png")
        round_img.save(round_path, format="PNG", optimize=True)
        
        # Adaptive foreground
        fg_size = sizes["foreground"]
        fg_img = make_adaptive_foreground(src, fg_size)
        fg_path = os.path.join(folder_path, "ic_launcher_foreground.png")
        fg_img.save(fg_path, format="PNG", optimize=True)
        
        print(f"Generated {folder}: legacy={legacy_size}x{legacy_size}, round={legacy_size}x{legacy_size}, fg={fg_size}x{fg_size}")
        
    print("\nIcon asset generation completed successfully!")

if __name__ == "__main__":
    main()
