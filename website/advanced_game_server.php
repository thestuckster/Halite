<html lang="en">
<head>
    <?php include 'includes/header.php'; ?>

    <title>Game Servers</title>

    <link href="lib/bootstrap.min.css" rel="stylesheet">
    <link href="style/general.css" rel="stylesheet">
    <link href="style/learn.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <?php include 'includes/navbar.php'; ?>
        <div class="row">
            <?php include 'includes/learn_sidebar.php'; ?>
            <div class="col-sm-9">

                <h1>Game Servers</h1>

                <h3>Hardware</h3>
                <p>All compilation and game execution is done on AWS EC2 m3.medium servers running Ubuntu 16.04. They have the following specs:
                    <ul>
                        <li>3.5 GB of RAM</li>
                        <li>~10 GB of disk space</li>
                        <li>1 CPU</li>
                    </ul>
                </p>

                <h3>Sandbox</h3>
                <p>During compilation and games, bots run as an unprivileged user in a Docker container with a read-only filesystem, limited memory, CPU and process count, and no internet access. Only the bot's own folder and <code>/tmp</code> are writable. The sandbox image is defined by <a href="https://github.com/thestuckster/Halite/blob/vps-lite/worker/sandbox.Dockerfile">this Dockerfile</a>.</p>

                    <h3>Compilation</h3>
                    <p>Bot compilation is done using <a href="https://github.com/thestuckster/Halite/blob/vps-lite/worker/compiler.py">this autocompile script</a>, inside the same sandbox.</p>
                    <p>If a file named <code>install.sh</code> exists in your submission, it is run before compilation with up to 10 minutes of runtime. By default the compile sandbox has no internet access, so vendor your dependencies into your zip (for example <code>node_modules/</code>, a Go <code>vendor/</code> folder, or <code>pip install --target .</code>).</p>
                    <p>
                        Your main file must be called <code>MyBot</code>. Your language is recognized using the file extension of your <code>MyBot</code> file:
                        <ul>
                            <li>TypeScript - <code>MyBot.ts</code> (compiled with <code>tsc</code> to <code>MyBot.js</code>; wins if <code>MyBot.js</code> is also present)</li>
                            <li>JavaScript - <code>MyBot.js</code></li>
                            <li>Go - <code>MyBot.go</code> (built with <code>go build</code>; uses your <code>go.mod</code> if present, otherwise the starter kit's GOPATH layout)</li>
                            <li>Python - <code>MyBot.py</code></li>
                        </ul>
                    </p>

                    <p>
                        The following versions are used:
                        <ul>
                            <li>Node.js 22, TypeScript 5 (target ES2020, CommonJS)</li>
                            <li>Go 1.23</li>
                            <li>Python 3.11, with <code>numpy</code> and <code>scipy</code> preinstalled</li>
                        </ul>
                    </p>

                    <h3>Games</h3>
                    <p>Bots are given <b>350 MB of RAM</b> and <b>one CPU core</b> each.</p>
                    <p>Currently, 20x20, 25x25, 30x30, 35x35, 40x40, 45x45, and 50x50 games are run. Games may be 2-6 player.</p>
                    <p>Games are always run using <a href="downloads.php">the most recent environment build</a>.</p>
                </p>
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
