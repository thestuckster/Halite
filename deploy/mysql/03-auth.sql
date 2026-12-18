-- Username/password accounts (replaces GitHub OAuth). Kept out of the User
-- table because much of the old code returns `SELECT * FROM User` rows to the browser.
-- Safe to re-run on an existing database:
--   docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' < deploy/mysql/03-auth.sql
CREATE TABLE IF NOT EXISTS `UserAuth` (
  `userID` mediumint(8) unsigned NOT NULL,
  `passwordHash` varchar(255) NOT NULL,
  PRIMARY KEY (`userID`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

ALTER TABLE `User` ADD UNIQUE INDEX IF NOT EXISTS `username` (`username`);
