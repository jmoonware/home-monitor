# home-monitor
Code for running home monitoring processes

Create a user (I usually call it 'autologger') and add them to the dialout, vidoe, spi, and gpio groups 

```
sudo adduser autologger
sudo usermod -aG dialout autologger
etc.
```

Clone this project (home-monitor) into the /home/autologger home directory.

Don't forget to:

```
uv sync
```

Drop autologger.service into /etc/systemd/system. This runs a single shell script which sources the correct python venv and runs the python script 'monitor\_run.py'

Then run:

```
systemctl enable autologger.service
```

Modify the 'monitor\_run.py' script for the appropriate hardware that is present.


