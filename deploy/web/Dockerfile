# The site is PHP 5.6-era code; run it on the official php:5.6-apache image
# rather than porting it. Build context: repository root.
FROM composer:2.2 AS composer

FROM php:5.6-apache

# Debian stretch is archived; point apt at archive.debian.org.
RUN printf 'deb http://archive.debian.org/debian stretch main\ndeb http://archive.debian.org/debian-security stretch/updates main\n' > /etc/apt/sources.list \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends git unzip zip python3 python3-pip python3-setuptools \
 && rm -rf /var/lib/apt/lists/* \
 && pip3 install --no-cache-dir trueskill==0.4.5 \
 && docker-php-ext-install mysqli \
 && a2enmod rewrite expires deflate headers

COPY --from=composer /usr/bin/composer /usr/local/bin/composer
COPY deploy/web/php.ini /usr/local/etc/php/conf.d/halite.ini
COPY deploy/web/apache.conf /etc/apache2/conf-enabled/halite.conf

COPY website /var/www/html
COPY environment /var/www/environment
COPY airesources /var/www/airesources
WORKDIR /var/www/html
RUN composer install --no-dev --no-interaction --prefer-dist \
 && ./archiveStarterPackages.sh \
 && ./archiveEnvironment.sh \
 && rm -rf /var/www/environment /var/www/airesources \
 && mkdir -p /var/www/storage \
 && chown -R www-data:www-data /var/www/html /var/www/storage

# halite.ini is mounted at /var/www/halite.ini (one level above the docroot).
