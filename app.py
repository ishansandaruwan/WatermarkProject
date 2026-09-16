import streamlit as st
import numpy as np
import cv2
from PIL import Image
from streamlit_drawable_canvas import st_canvas

st.set_page_config(page_title="Watermark Remover", layout="centered")
st.title("Watermark Remover Tool 🖌️")

uploaded_file = st.file_uploader("Upload an Image", type=["png", "jpg", "jpeg"])

if uploaded_file is not None:
    image = Image.open(uploaded_file).convert("RGB")
    img_array = np.array(image)
    
    st.info("Watermark එක ඇති තැන Brush එකෙන් Draw කර ලකුණු කරන්න:")
    
    canvas_result = st_canvas(
        fill_color="rgba(255, 255, 255, 1)",
        stroke_width=15,
        stroke_color="#FFFFFF",
        background_image=image,
        update_streamlit=True,
        height=image.height,
        width=image.width,
        drawing_mode="freedraw",
        key="canvas",
    )

    if st.button("Remove Watermark"):
        if canvas_result.image_data is not None:
            mask = canvas_result.image_data[:, :, 0]
            mask = mask.astype(np.uint8)
            
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            restored_bgr = cv2.inpaint(img_bgr, mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)
            restored_rgb = cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2RGB)
            
            st.success("Watermark එක ඉවත් කරන ලදී!")
            st.subheader("Result:")
            st.image(restored_rgb, use_container_width=True)