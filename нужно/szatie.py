from PIL import Image
import os

# Функция для сжатия изображения
def compress_image(input_path, output_path, quality):
    try:
        # Открытие изображения
        with Image.open(input_path) as img:
            # Сжатие изображения в формат webp с указанным качеством
            img.save(output_path, 'WEBP', quality=quality)
        print(f"Изображение сохранено с качеством {quality}% в {output_path}")
    except Exception as e:
        print(f"Ошибка при сжатии изображения: {e}")

# Функция для обработки всех уровней сжатия от 10% до 90%
def batch_compress(input_image_path, output_folder):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for quality in range(0, 101, 10):  # Качество от 10 до 100
        output_image_path = os.path.join(output_folder, f"compressed_{quality}.webp")
        compress_image(input_image_path, output_image_path, quality)

# Пример использования
input_image_path = 'example.png'  # Укажите путь к изображению
output_folder = 'сжатие'  # Папка для сохранения

batch_compress(input_image_path, output_folder)
