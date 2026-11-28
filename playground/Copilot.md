There are few corrections need to be made before proceeding further.

1. Username need not to be unique. The Email should be unique. Right now registration the register route is not creating an access token.
2. The populated user dev doesn't contain password. Modify the models to have a compulsory password. Password is always required to login and register so it cannot be null. Also create password to the user dev.
3. Logout router is incomplete.
4. There are 2 navbars appearing on the UI page. Correct it.
5.
