import streamlit as st
import os
from database import get_last_seen, create_database

st.set_page_config(
    page_title="Where Did I Keep It?",
    page_icon="🔍",
    layout="wide"
)

create_database()

st.title("🔍 Where Did I Keep It?")
st.subheader("Your Personal AI Memory Assistant")

st.write(
    "Can't remember where you kept something? "
    "Ask your AI memory assistant!"
)

st.divider()

object_name = st.text_input(
    "What are you looking for?",
    placeholder="Example: bottle, laptop, book..."
)

if st.button("Search My Memory 🔎"):

    if object_name.strip():

        result = get_last_seen(object_name.strip())

        if result:

            name, location, timestamp, image_path = result

            st.success(f"I found your {name}!")

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### 📍 Last Known Location")
                st.write(location)

                st.markdown("### 🕒 Last Seen")
                st.write(timestamp)

            with col2:
                st.markdown("### 📸 Memory Image")

                if image_path and os.path.exists(image_path):
                    st.image(image_path, caption=f"Last seen: {name}")
                else:
                    st.warning("Image is no longer available.")

        else:
            st.error(
                f"Sorry! I haven't seen '{object_name}' yet."
            )

    else:
        st.warning("Please enter an object name.")

st.divider()

st.caption(
    "Where Did I Keep It? | AI-powered Visual Memory Prototype"
)