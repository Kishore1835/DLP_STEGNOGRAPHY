from PIL import Image

def binary_to_text(binary_data):
    chars = [binary_data[i:i+8] for i in range(0, len(binary_data), 8)]
    text = ''
    for char in chars:
        if len(char) == 8:
            text += chr(int(char, 2))
    return text

def extract_data_from_image(image_path):
    image = Image.open(image_path)
    image = image.convert('RGB')
    pixels = list(image.getdata())

    binary_data = ""

    for pixel in pixels:
        r, g, b = pixel
        binary_data += str(r & 1)
        binary_data += str(g & 1)
        binary_data += str(b & 1)

    extracted_text = binary_to_text(binary_data)

    end_marker = "###END###"
    end_index = extracted_text.find(end_marker)

    if end_index != -1:
        return extracted_text[:end_index]
    else:
        return None