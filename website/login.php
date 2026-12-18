<!DOCTYPE html>
<html lang="en">
<head>
    <?php include 'includes/header.php'; ?>

    <title>Sign in</title>

    <link href="lib/bootstrap.min.css" rel="stylesheet">
    <link href="style/general.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <?php include 'includes/navbar.php'; ?>
        <div class="row">
            <div class="col-sm-5">
                <h2>Sign in</h2>
                <form id="loginForm">
                    <div class="form-group">
                        <label for="loginUsername">Username</label>
                        <input class="form-control" id="loginUsername" name="username" autocomplete="username" required>
                    </div>
                    <div class="form-group">
                        <label for="loginPassword">Password</label>
                        <input class="form-control" id="loginPassword" name="password" type="password" autocomplete="current-password" required>
                    </div>
                    <p class="text-danger" id="loginError"></p>
                    <button type="submit" class="btn btn-primary">Sign in</button>
                </form>
                <p style="margin-top: 15px;"><small>Forgot your password? Ask whoever runs this server to reset it.</small></p>
            </div>
            <div class="col-sm-5 col-sm-offset-1">
                <h2>Create an account</h2>
                <form id="registerForm">
                    <div class="form-group">
                        <label for="registerUsername">Username</label>
                        <input class="form-control" id="registerUsername" name="username" autocomplete="username"
                               pattern="[A-Za-z0-9_\-]{2,32}" title="2-32 characters: letters, numbers, - and _" required>
                    </div>
                    <div class="form-group">
                        <label for="registerPassword">Password</label>
                        <input class="form-control" id="registerPassword" name="password" type="password" autocomplete="new-password" minlength="8" required>
                    </div>
                    <div class="form-group">
                        <label for="registerInvite">Invite code</label>
                        <input class="form-control" id="registerInvite" name="inviteCode" autocomplete="off" required>
                    </div>
                    <p class="text-danger" id="registerError"></p>
                    <button type="submit" class="btn btn-default">Create account</button>
                </form>
            </div>
        </div>
        <?php include 'includes/footer.php'; ?>
    </div>

    <script src="https://ajax.googleapis.com/ajax/libs/jquery/2.2.4/jquery.min.js"></script>
    <script src="https://maxcdn.bootstrapcdn.com/bootstrap/3.3.6/js/bootstrap.min.js"></script>
    <script src="script/backend.js"></script>
    <script src="script/general.js"></script>
    <script>
    $(function() {
        function wire(formID, endpoint, errorID) {
            $("#" + formID).on("submit", function(e) {
                e.preventDefault();
                var $button = $(this).find("button").prop("disabled", true);
                $("#" + errorID).text("");
                $.ajax({ url: "api/web/" + endpoint, method: "POST", data: $(this).serialize(), dataType: "json" })
                    .done(function(result) {
                        window.location.href = "user.php?userID=" + result.userID;
                    })
                    .fail(function(xhr) {
                        var message = (xhr.responseJSON && xhr.responseJSON.error) ||
                            ("Something went wrong (HTTP " + xhr.status + "). " +
                             $("<div>").html(xhr.responseText || "").text().trim().slice(0, 200));
                        $("#" + errorID).text(message);
                        $button.prop("disabled", false);
                    });
            });
        }
        wire("loginForm", "login", "loginError");
        wire("registerForm", "register", "registerError");
    });
    </script>
</body>
</html>
