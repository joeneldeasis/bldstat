# Security

Only the latest release gets fixes.

Please report a vulnerability privately: on GitHub, open the **Security** tab and choose **Report a vulnerability**. Do
not open a public issue. Include the version, your system, and the steps that show the problem. You will get a reply as
soon as the maintainer can manage; this is a volunteer project, so no time is promised.

Of most interest:

- text from a process, mount or interface that controls the terminal
- a signal or priority change reaching a process other than the one chosen
- the installer changing files that are not its own

Bldstat makes no network connections, never raises its own privileges, and does not need root.
