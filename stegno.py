from PIL import Image

def text_to_binary(text):
    return ''.join(format(ord(char), '08b') for char in text)

def hide_data_in_image(image_path, secret_text, output_path):
    image = Image.open(image_path)
    image = image.convert('RGB')
    pixels = list(image.getdata())

    secret_text += "###END###"
    binary_secret = text_to_binary(secret_text)

    if len(binary_secret) > len(pixels) * 3:
        raise ValueError("Secret text is too large for the selected image.")

    new_pixels = []
    data_index = 0

    for pixel in pixels:
        r, g, b = pixel
        rgb = [r, g, b]

        for i in range(3):
            if data_index < len(binary_secret):
                rgb[i] = (rgb[i] & ~1) | int(binary_secret[data_index])
                data_index += 1

        new_pixels.append(tuple(rgb))

    new_pixels.extend(pixels[len(new_pixels):])

    stego_image = Image.new(image.mode, image.size)
    stego_image.putdata(new_pixels)
    stego_image.save(output_path)