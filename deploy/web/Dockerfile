# The site is PHP 5.6-era code, so it runs on the official php:5.6-apache image.
# That image is Debian 9 (stretch), whose package archive can no longer be used
# reliably, so nothing below runs apt on it: everything it needs is built in
# separate stages on current images and copied in. Build context: repository root.

# --- PHP dependencies (SwiftMailer), resolved for PHP 5.6 ----------------------
FROM composer:2.2 AS composer
WORKDIR /app
COPY website/composer.json ./
RUN composer config platform.php 5.6.40 \
 && composer install --no-dev --no-interaction --prefer-dist --no-progress

# --- Starter package and engine source downloads -------------------------------
FROM debian:bookworm-slim AS archives
RUN apt-get update && apt-get install -y --no-install-recommends zip \
 && rm -rf /var/lib/apt/lists/*
COPY airesources /build/airesources
COPY environment /build/environment
COPY website/archiveStarterPackages.sh website/archiveEnvironment.sh /build/website/
RUN /build/website/archiveStarterPackages.sh && /build/website/archiveEnvironment.sh

# --- Python for the TrueSkill rating scripts ------------------------------------
# A relocatable CPython build (python-build-standalone via uv). It only needs
# glibc 2.17, so it runs on the stretch-based image without any packages.
FROM debian:bookworm-slim AS python
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN UV_PYTHON_INSTALL_DIR=/opt/uv-python uv python install cpython-3.12-linux-x86_64-gnu \
 && mv "$(ls -d /opt/uv-python/cpython-3.12.*-linux-x86_64-gnu)" /opt/python \
 && uv pip install --python /opt/python/bin/python3 --break-system-packages trueskill==0.4.5 \
 && /opt/python/bin/python3 -W ignore -m compileall -q /opt/python/lib/python3.12/site-packages/trueskill \
 && /opt/python/bin/python3 -c "import trueskill"

# --- The website ----------------------------------------------------------------
FROM php:5.6-apache

# The image ships its compiler toolchain, so building mysqli needs no apt.
RUN docker-php-ext-install mysqli \
 && a2enmod rewrite expires deflate headers

COPY --from=python /opt/python /opt/python
RUN ln -s /opt/python/bin/python3 /usr/local/bin/python3 \
 && python3 -c "import trueskill; print('trueskill ok')"

COPY deploy/web/php.ini /usr/local/etc/php/conf.d/halite.ini
COPY deploy/web/apache.conf /etc/apache2/conf-enabled/halite.conf

COPY website /var/www/html
COPY --from=composer /app/vendor /var/www/html/vendor
COPY --from=archives /build/website/downloads /var/www/html/downloads
RUN mkdir -p /var/www/storage \
 && chown -R www-data:www-data /var/www/html /var/www/storage

# halite.ini is mounted at /var/www/halite.ini (one level above the docroot).
