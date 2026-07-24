import easyocr
import numpy as np

reader = easyocr.Reader(["en"], gpu=False)


def extract_text(image):
    """
    Extract text from a screenshot using EasyOCR.
    """
    image_array = np.array(image)

    results = reader.readtext(
        image_array,
        detail=0,
        paragraph=True
    )
    extracted_text = "\n".join(results)

    return extracted_text