<!DOCTYPE html>
<html lang="en">
<head>
    <?php include 'includes/header.php'; ?>

    <title>Account</title>

    <link href="lib/bootstrap.min.css" rel="stylesheet">
    <link href="style/general.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <?php include 'includes/navbar.php'; ?>
        <div class="row">
            <div class="col-sm-5">
                <h2>Change password</h2>
                <form id="passwordForm">
                    <div class="form-group">
                        <label for="currentPassword">Current password</label>
                        <input class="form-control" id="currentPassword" name="currentPassword" type="password" autocomplete="current-password" required>
                    </div>
                    <div class="form-group">
                        <label for="newPassword">New password</label>
                        <input class="form-control" id="newPassword" name="newPassword" type="password" autocomplete="new-password" minlength="8" required>
                    </div>
                    <p id="passwordResult"></p>
                    <button type="submit" class="btn btn-primary">Change password</button>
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
        var session = getSession();
        if(session == null || session.userID == null) {
            window.location.href = "login.php";
            return;
        }
        $("#passwordForm").on("submit", function(e) {
            e.preventDefault();
            var form = this;
            $.ajax({ url: "api/web/password", method: "POST", data: $(form).serialize(), dataType: "json" })
                .done(function() {
                    $("#passwordResult").attr("class", "text-success").text("Password changed.");
                    form.reset();
                })
                .fail(function(xhr) {
                    var message = (xhr.responseJSON && xhr.responseJSON.error) || "Something went wrong. Try again.";
                    $("#passwordResult").attr("class", "text-danger").text(message);
                });
        });
    });
    </script>
</body>
</html>
