import logging
from commandwork.worker import *
from commandwork.controller import *
from commandwork.cwlogger import *
from datalogger.datawriter import DataWriter
from adafruit_dht import DHT22
import board
import time
import os
import data_url # contains private url for remote data logging
from anemometer.picodevice import PicoDevice as AnemometerDevice
from wifiswitch.picodevice import WifiSwitchDevice

StartDataLogging(level=logging.DEBUG,log_file='hm_log.txt')
url=data_url.url

thePicoAnemometer = AnemometerDevice()
theWifiSwitch = WifiSwitchDevice()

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
switch_thp_location = 'indoor'
switch_state_keys=['switch1_state','switch2_state'] #

class LogSwitchValues(Worker):
	def Execute(self):
		retA = self.device.ReadTHPA()
		retB = self.device.ReadTHPB()
		for tag,ret in zip(['A','B'],[retA,retB]):
			for key in thp_keys:
				if ret and key in ret:
					self.data_logger.LogData(key.replace('bme',switch_thp_location+tag),ret[key])
		retState = self.device.ReadSwitchState()
		for key in switch_state_keys:
			if retState and key in retState:
				self.data_logger.LogData(key,retState[key])

thp_location = 'garage'

class LogTHPValues(Worker):
	def Execute(self):
		ret=self.device.ReadTHP()
		for key in thp_keys:
			if ret and key in ret:
				self.data_logger.LogData(key.replace('bme',thp_location),ret[key])

# on GPIO 4 (header pin 7)
theDHT22 = DHT22(board.D4)

class LogDHTValues(Worker):
	def Execute(self):
		try:
	        # read twice; sometimes get bad value first time
			T=theDHT22.temperature
			time.sleep(0.1)
			T=theDHT22.temperature
			if T!=None:
				self.data_logger.LogData("basement_T",T)
			H=theDHT22.humidity
			time.sleep(0.1)
			H=theDHT22.humidity
			if H!=None:
				self.data_logger.LogData("basement_H",H)
		except RuntimeError as rte:
			logging.getLogger(__name__).error("LogDHTValues: {0}".format(rte))

class LogGPUTemperature(Worker):
	def Init(self):
		# make sure process is member of video group or this will fail
		self.vccmd='/usr/bin/vcgencmd measure_temp'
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
		self.data_logger.LogData("HB_GPU_T",T)

# happy-case test
def logSomeData():
	dw=DataWriter(settings={'data_root':'data_hl','data_url':url})
	tc1=LogWindValues(settings={'blocking':False,'loop_count':-1,'loop_interval':2,'data_logger':dw,'device':thePicoAnemometer})
	tc2=LogTHPValues(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dw,'device':thePicoAnemometer})
	tc3=LogDHTValues(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dw})

	tc4=LogGPUTemperature(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dw})
	tc5=LogSwitchValues(settings={'blocking':False,'loop_count':-1,'loop_interval':60,'data_logger':dw,'device':theWifiSwitch})
	ctrl=Controller()
	# Need to set after constructor finishes!
	ctrl.max_exception_count=-1
	ctrl.Run()
	ctrl.RunRecipe([dw,tc1,tc2,tc3,tc4,tc5]) 
	while ctrl.Status()==True:
		time.sleep(1)

logSomeData() # should run forever
