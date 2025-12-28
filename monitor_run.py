import logging
from commandwork.worker import *
from commandwork.controller import *
from commandwork.cwlogger import *
from datalogger.datawriter import DataWriter
# import Adafruit_DHT as dht
import time
import os
import data_url # contains private url for remote data logging
from anemometer.picodevice import *

StartDataLogging(level=logging.DEBUG,log_file='hm_log.txt')
url=data_url.url

thePicoAnemometer = PicoDevice() 

class LogWindValues(Worker):
	def Execute(self):
		ret = self.device.ReadWindValues() 
		vmph = -1
		angle = -1
		if ret and 'wind_v_mph' in ret:
			vmph=ret['wind_v_mph']
		if ret and 'wind_a_deg' in ret:
			angle=ret['wind_a_deg']
		if vmph >=0 and vmph < 100: # filter garbage
			self.data_logger.LogData('wind_vmph',vmph)
		if angle >= 0:
			self.data_logger.LogData('wind_angle',angle)

thp_keys = ['bme_T_C','bme_H_perc','bme_P_inHg']
thp_location = 'garage'

class LogTHPValues(Worker):
	def Execute(self):
		ret=self.device.ReadTHP()
		for key in thp_keys:
			if ret and key in ret:
				self.data_logger.LogData(key.replace('bme',thp_location),ret[key])

class LogGPUTemperature(Worker):
	def Init(self):
		self.blocking=False
		self.loop_count=-1
		self.loop_interval=60
		# make sure process is member of video group or this will fail
		self.vccmd='/opt/vc/bin/vcgencmd measure_temp'
	def Execute(self):
		# this logs the GPU temperature
		T=-999
		with os.popen(self.vccmd) as p:
			ts=p.readline()
		if ts:
			toks=ts.strip().split('=')
			if len(toks)==2:
				tstr=toks[1].split('\'')[0]
				T=float(tstr)
		self.logger.debug("GPU Temp=\t{0:.1f} C\t{1:.1f} F".format(T,9*T/5+32))
		self.data_logger.LogData("GPU_T",T)

# happy-case test
def logSomeData():
	dw=DataWriter(settings={'data_root':'data_hl','data_url':url})
	tc1=LogWindValues(settings={'blocking':False,'loop_count':-1,'loop_interval':2,'data_logger':dw,'device':thePicoAnemometer})
	tc2=LogTHPValues(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dw,'device':thePicoAnemometer})

#	tc3=LogGPUTemperature(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dl})
	ctrl=Controller()
	# Need to set after constructor finishes!
	ctrl.max_exception_count=-1
	ctrl.Run()
	ctrl.RunRecipe([dw,tc1,tc2]) # ,tc3])
	while ctrl.Status()==True:
		time.sleep(1)

logSomeData() # should run forever
