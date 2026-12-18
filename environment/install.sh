# Install the Halite environment from your Halite site.
# Usage: HALITE_URL=https://halite.example.com sh install.sh
: "${HALITE_URL:?Set HALITE_URL to your Halite site, e.g. https://halite.example.com}"
curl -fsSL "${HALITE_URL%/}/downloads/environment/HaliteEnvironment-Source.zip" -o "HaliteEnvironment-Source.zip"
mkdir HaliteEnvironment-Source
unzip HaliteEnvironment-Source.zip -d HaliteEnvironment-Source
rm HaliteEnvironment-Source.zip
cd HaliteEnvironment-Source
make
mv halite ../
cd ../
rm -r HaliteEnvironment-Source
