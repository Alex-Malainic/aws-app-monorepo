import streamlit as st
import requests
import os

# Get FastAPI URL from environment variable
FASTAPI_URL = os.getenv("FASTAPI_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="Streamlit + FastAPI Demo",
    page_icon="🚀",
    layout="wide"
)

# Title
st.title("🚀 Streamlit + FastAPI Demo")

# Architecture Information
st.header("🏗️ Security Architecture")
st.markdown("""
This application demonstrates a secure AWS ECS deployment with:

**Network Security:**
- ✅ FastAPI runs on an **internal ALB** (not publicly accessible)
- ✅ Streamlit runs on a **public ALB** (internet-facing)
- ✅ All ECS tasks in **private subnets** with no public IPs
- ✅ NAT Gateway for outbound internet access

**Security Group Chain:**
1. **Internet** → Public ALB (HTTP/HTTPS)
2. **Public ALB** → Streamlit Tasks (port 8501)
3. **Streamlit Tasks** → Internal ALB (HTTP)
4. **Internal ALB** → FastAPI Tasks (port 8000)

**Defense in Depth:**
- FastAPI is completely isolated from the internet
- Only Streamlit can communicate with FastAPI
- Least privilege security group rules
""")

st.divider()

# FastAPI Integration Section
st.header("🔌 FastAPI Integration")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Health Check")
    if st.button("Check FastAPI Health", type="primary"):
        try:
            with st.spinner("Checking health..."):
                response = requests.get(f"{FASTAPI_URL}/health", timeout=5)
                response.raise_for_status()
                data = response.json()
                st.success(f"✅ FastAPI Status: {data.get('status', 'unknown')}")
                st.json(data)
        except requests.exceptions.Timeout:
            st.error("⏱️ Request timed out. FastAPI might be unreachable.")
        except requests.exceptions.ConnectionError:
            st.error("🔌 Connection error. Cannot reach FastAPI service.")
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Error: {str(e)}")

with col2:
    st.subheader("Fetch Data")
    if st.button("Get Data from FastAPI", type="primary"):
        try:
            with st.spinner("Fetching data..."):
                response = requests.get(f"{FASTAPI_URL}/api/data", timeout=5)
                response.raise_for_status()
                data = response.json()
                st.success("✅ Data retrieved successfully!")
                st.json(data)
                
                # Display data items
                st.write("**Items:**")
                for item in data.get("data", []):
                    st.write(f"- {item}")
                st.write(f"**Total Count:** {data.get('count', 0)}")
        except requests.exceptions.Timeout:
            st.error("⏱️ Request timed out. FastAPI might be unreachable.")
        except requests.exceptions.ConnectionError:
            st.error("🔌 Connection error. Cannot reach FastAPI service.")
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Error: {str(e)}")

st.divider()

# Connection Information
st.header("🔗 Connection Information")
st.info(f"**FastAPI URL:** `{FASTAPI_URL}`")
st.caption("This URL points to the internal ALB DNS name, only accessible from within the VPC.")

# Footer
st.divider()
st.caption("Built with ❤️ using Streamlit and FastAPI on AWS ECS")
