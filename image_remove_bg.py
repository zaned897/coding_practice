from PIL import Image
from pathlib import Path

class ProcessingException(Exception):
    """Custom base exception for internal processing"""
    pass

def process_image(image_path:Path, output_path:Path, new_width: int) -> None:
    """Read an image and convert it into a black and transparent background png
        TODO: Complete the doc-strings args please @Raul Venegas
    """

    img = Image.open(image_path)

    img.putdata([
        (255, 255, 255, 0) if item[0] >= 240 and item[1] >= 240 and item[2] >= 240 else 255 for item in img.getdata()
    ])

    new_height = int(img.size[1] * (new_width / img.size[0]))
    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
    try:
        img_resized.save(output_path, 'PNG')
    except Exception as e:
        raise ProcessingException(f"There is an error on processing function: {e}")

    return True
