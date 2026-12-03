# ==============================================================================
# SAYZEK-ATP-PUSULA — Multi-Stage Production Edge Container
# Aşama 1: C++17 RTOS çıkarım çekirdeği (cpp/edge_rt_demo) derlemesi
# Aşama 2: Python 3.12 runtime + sayzek-atp-pusula + derlenmiş C++ ikilisi
# ==============================================================================

# ------------------------------------------------------------------------------
# Stage 1: C++17 Builder
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS cpp-builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        cmake \
        g++ \
        make \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build/cpp
COPY cpp/ ./

RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build build --parallel "$(nproc)" \
    && strip build/edge_rt_demo

# ------------------------------------------------------------------------------
# Stage 2: Minimal Python 3.12 Edge Runtime
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Aşama 1'de derlenen sıfır dinamik tahsisli C++17 RTOS ikilisini kopyala
COPY --from=cpp-builder /build/cpp/build/edge_rt_demo /usr/local/bin/edge_rt_demo

WORKDIR /app

# Paket kurulumu için gerekli kaynakları kopyala
COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY ros2/ ./ros2/

RUN pip install --upgrade pip \
    && pip install --no-cache-dir .

# Savunma sanayii konteyner güvenliği: root olmayan kullanıcı ile çalıştır
RUN useradd --create-home --shell /bin/bash pusula \
    && chown -R pusula:pusula /app
USER pusula

ENTRYPOINT ["python", "-m", "pusula"]
CMD ["demo"]
