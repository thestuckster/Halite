<html lang="en">
<head>
    <?php include 'includes/header.php'; ?>

    <title>Downloads</title>

    <link href="lib/bootstrap.min.css" rel="stylesheet">
    <link href="style/general.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <?php include 'includes/navbar.php'; ?>
        <div class="row">
            <div class="col-sm-12">
                <h1>Downloads</h1>

                <h2>Starter Packages</h2>
                <ul>
                    <li><a href="downloads/starterpackages/Halite-TypeScript-Starter-Package.zip">TypeScript (Node.js 22)</a></li>
                    <li><a href="downloads/starterpackages/Halite-JavaScript-Starter-Package.zip">JavaScript (Node.js 22)</a></li>
                    <li><a href="downloads/starterpackages/Halite-Go-Starter-Package.zip">Go 1.23</a></li>
                    <li><a href="downloads/starterpackages/Halite-Python-Starter-Package.zip">Python 3</a></li>
                </ul>

                <h2>Game Environment</h2>
                <p>The environment is on version <b>1.1</b>. This version of the environment was posted on December 9th.</p>

                <h3>Linux/macOS</h3>
                <p>Execute:</p>
                <?php $siteURL = htmlspecialchars(rtrim($config['site']['url'], '/')); ?>
                <pre><code>curl -fsSL <?php echo $siteURL; ?>/downloads/environment/HaliteEnvironment-Source.zip -o env.zip && unzip -q env.zip -d halite-env && make -C halite-env && mv halite-env/halite . && rm -r env.zip halite-env</code></pre>
                <p>You should see a file titled "halite" in your current directory. This is the game environment. Put it in the root directory of your starter package.</p>

                <h3>Windows</h3>
                <p>Download the halite.exe executable from <a href="https://ci.appveyor.com/project/Sydriax/halite/build/artifacts">here</a>. Put it in the root directory of your starter package.</p>

                <h3>Building from Source</h3>
                <p>Extract <a href="downloads/environment/HaliteEnvironment-Source.zip">this archive</a>.</p>
                <p>If you are on Unix, run <code>make</code> inside the extracted folder. The halite binary will now run the environment.</p>
                <p>If you are on Windows, run the "make.bat" file. The file named "halite.exe" is your new environment binary.</p>
            </div>
        </div>
        <?php include 'includes/footer.php'; ?>
    </div>

    <script src="https://ajax.googleapis.com/ajax/libs/jquery/2.2.4/jquery.min.js"></script>
    <script src="https://maxcdn.bootstrapcdn.com/bootstrap/3.3.6/js/bootstrap.min.js"></script>
    <script src="script/backend.js"></script>
    <script src="script/general.js"></script>
</body>
</html>
