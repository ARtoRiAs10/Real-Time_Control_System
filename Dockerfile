# One image, one dashboard per container (compose overrides the command).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY real_time_control_systems/ ./real_time_control_systems/
COPY streamlit_app.py ./streamlit_app.py
COPY pages/ ./pages/
COPY .streamlit/ ./.streamlit/
RUN useradd -m streamlit && chown -R streamlit:streamlit /app
USER streamlit
EXPOSE 8501
# Default: unified multipage app (root streamlit_app.py, all 9 dashboards).
# Compose services override this with their standalone project apps.
# Shell form so cloud platforms that inject $PORT (Render/Railway/Fly) work
# without a rebuild; compose services pass an explicit --server.port instead.
CMD sh -c "streamlit run streamlit_app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"
