# One image, one dashboard per container (compose overrides the command).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY real_time_control_systems/ ./real_time_control_systems/
RUN useradd -m streamlit && chown -R streamlit:streamlit /app
USER streamlit
EXPOSE 8501
# Default: project 01. Each compose service overrides this with its own app.
# Shell form so cloud platforms that inject $PORT (Render/Railway/Fly) work
# without a rebuild; compose services pass an explicit --server.port instead.
CMD sh -c "streamlit run real_time_control_systems/01_rtos_drone_flight_controller/streamlit_app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"
