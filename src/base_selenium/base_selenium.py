import os
import sys
import time
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from src.config import settings
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.alert import Alert

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.base_selenium.check_elements import CheckElementDriver
from src.base_selenium.conditions import Conditions
from src.base_selenium.check_results import ProcessResultAction


class BaseSelenium:

	def __init__(self, driver='chrome', driver_instance=None, timeout=10):
		self.timeout = timeout
		if driver_instance is None:
			from src.base_selenium import setup_driver
			factories = {
				'chrome': setup_driver.custome_chrome,
				'chrome_headless': setup_driver.custome_chrome_headless,
				'chrome_mobile': setup_driver.custom_version_mobile,
				'chrome_mobile_headless': setup_driver.custom_version_mobile_headless,
				'firefox': setup_driver.custome_firefox,
				'chrome_grid': setup_driver.chrome_grid,
			}
			if driver not in factories:
				raise ValueError(f"Unsupported driver: {driver}")
			self._driver = factories[driver]()
		else:
			self._driver = driver_instance
		try:
			# Explicit waits have one predictable timeout; do not mix implicit waits.
			self._driver.implicitly_wait(0)
			self._driver.set_page_load_timeout(settings.LOAD_TIME_OUT)
		except Exception:
			self._driver.quit()
			raise
		self.check_element = CheckElementDriver()
		self.condition = Conditions()
		self.check_result = ProcessResultAction(self._driver, self)

	def get_domain(self, domain):
		return self._driver.get(domain)

	def get_title(self):
		return self._driver.title

	def get_title_by_js(self):
		return self._driver.execute_script("return document.title")

	def get_current_url(self):
		return self._driver.current_url

	def get_current_url_by_js(self):
		return self._driver.execute_script("return document.URL")

	def get_origin(self):
		return self._driver.execute_script("return window.location.origin;")

	def get_user_agent(self):
		return self._driver.execute_script("return navigator.userAgent;")

	def get_element_text(self, element):
		try:
			return element.text
		except:
			return ""

	def get_page_source(self):
		return self._driver.page_source

	def get_status_code(self):
		raise NotImplementedError("Browser response status is not captured. Use a dedicated API test; no separate HEAD request is sent.")

	def get_element_attribute(self, element, attribute):
		return element.get_attribute(attribute)

	def get_element_size(self, element):
		return element.size

	def get_element_location(self, element):
		return element.location

	def get_element_tag_name(self, element):
		return element.tag_name

	def get_element_value_of_css_property(self, element, property):
		return element.value_of_css_property(property)

	def get_cookies(self):
		return self._driver.get_cookies()

	def save_cookie(self, domain):
		self._driver.add_cookie({'domain': domain})

	def go_back(self):
		return self._driver.back()

	def go_forward(self):
		return self._driver.forward()

	def close_driver(self):
		return self._driver.close()

	def quit_driver(self):
		print("Quit driver")
		return self._driver.quit()

	def refresh_page(self):
		self._driver.refresh()
		

	# ========================== EVENT CLICK ================================
	def click_to_element(self, element):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		element.click()

	def click_to_element_by_script(self, element):
		if not self.is_element_display(element):
			raise Exception("Element is not displayed and cant click")
		try:
			self._driver.execute_script("arguments[0].click();", element)
		except:
			raise Exception('You can\'t click to element by script')

	def click_to_element_switch_new_tab(self, element):
		try:
			self._driver.execute_script("$(arguments[0]).click();", element)
			self.switch_to_new_window()
		except:
			raise Exception('You can\'t click to element and switch to new tab')

	def double_click_element(self, element):
		actions = ActionChains(self._driver)
		actions.double_click(element)
		actions.perform()

	def submit_to_element(self, element):
		return element.submit()

	# ========================== EVENT INPUT ================================
	def input_to_element(self, element, value):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		return element.send_keys(value)

	def input_enter_to_element(self, element, value):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		element.send_keys(value)
		element.send_keys(Keys.ENTER)

	def input_to_element_by_script(self, element, value):
		try:
			self._driver.execute_script(f"arguments[0].setAttribute('value', '{value}')", element)
		except:
			raise Exception('Input by js is not sucess. Please try')

	def get_element_rect(self, element):
		return element.rect

	def click_element_input(self, element, value):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		try:
			element.click()
			element.send_keys(value)
		except:
			raise Exception('Click and Input by js is not sucess. Please try')

	def enter_to_element(self, element):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		try:
			element.send_keys(Keys.ENTER)
		except:
			raise Exception('Enter to element by js is not sucess. Please try')

	def double_enter_to_element(self, element):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		try:
			element.send_keys(Keys.ENTER)
			element.send_keys(Keys.ENTER)
		except:
			raise Exception('Double enter to element is failed. Please try')

	def clear_text_in_element(self, element):
		return element.clear()

	def clear_data_element(self, element):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		element.send_keys(Keys.CONTROL + "a")
		element.send_keys(Keys.DELETE)

	def move_and_click_element(self, element):
		WebDriverWait(self._driver, self.timeout).until(
			lambda _: element.is_displayed() and element.is_enabled())
		action = ActionChains(self._driver)
		action.move_to_element(element)
		action.click()
		action.perform()

	def drag_and_drop_from_element1_to_element2(self, element_1, element_2):
		if not self.check_element.is_element_visible(element_1):
			raise RuntimeError("Source element is not visible")
		action = ActionChains(self._driver)
		action.drag_and_drop(element_1, element_2)
		action.release()
		action.perform()

	def drag_and_drop_by_click_hold(self, element1, element2):
		try:
			ActionChains(self._driver).click_and_hold(element1).move_to_element(element2).release().perform()
			return True
		except:
			return False

	def move_and_click_two_element(self, element_1, element_2):
		try:
			action = ActionChains(self._driver)
			action.move_to_element(element_1).click(element_2).release()
			action.perform()
			return True
		except:
			return False

	# ========================== EVENT SWITCH ================================
	def switch_to_parent_iframe(self):
		try:
			self._driver.switch_to.parent_frame()
			return True
		except:
			print('Cant switch to parent frame')
			return False

	def switch_to_iframe(self, element):
		try:
			self._driver.switch_to.frame(element)
		except:
			raise ValueError('You provide is not switch success. please check again')

	def switch_to_new_window(self):
		try:
			self._driver.switch_to.window(self._driver.window_handles[-1])
		except:
			raise ValueError('Error when switch to last window')

	def switch_to_first_window(self):
		try:
			self._driver.switch_to.window(self._driver.window_handles[0])
		except:
			raise ValueError('Error when switch to first window')

	def switch_to_current_window(self):
		self._driver.switch_to.window(self._driver.current_window_handle)

	def switch_to_default_content(self):
		try:
			return self._driver.switch_to.default_content()
		except:
			raise ValueError('Cant switch to default content')

	def open_news_window(self, link):
		self._driver.execute_script('window.open("{}","_blank");'.format(link))

	def scroll_to_element(self, element):
		try:
			self._driver.execute_script("arguments[0].scrollIntoView(true);", element)
		except:
			raise ValueError('Có thể bạn không thể di chuyển tới element. Vui lòng kiểm tra lại')

	def move_mouse_to_element(self, element):
		action = webdriver.ActionChains(self._driver)
		action.move_to_element(element)
		action.perform()

	# ========================== EVENT ALERT ================================
	def accept_alert(self):
		try:
			Alert(self._driver).accept()
			return True
		except:
			return False

	def dismiss_alert(self):
		try:
			Alert(self._driver).dismiss()
			return True
		except:
			return False

	def get_text_alert(self):
		try:
			return Alert(self._driver).text
		except:
			return False

	@staticmethod
	def normalize_locator_type(locator_type):
		value = locator_type.strip().lower().replace('_', ' ')
		aliases = {'css': 'css selector', 'tag': 'tag name', 'class': 'class name'}
		value = aliases.get(value, value)
		if value not in {'xpath', 'id', 'name', 'tag name', 'class name',
		                 'css selector', 'link text', 'partial link text'}:
			raise ValueError(f"Unsupported locator type: {locator_type}")
		return value

	def get_element(self, locator, locator_type='xpath'):
		by = self.normalize_locator_type(locator_type)
		return WebDriverWait(self._driver, self.timeout).until(
			EC.presence_of_element_located((by, locator)))

	def get_list_element(self, locator, locator_type='xpath'):
		return self._driver.find_elements(self.normalize_locator_type(locator_type), locator)

	@staticmethod
	def get_path_photo(name_file, prefix):
		return os.path.join(f'/{prefix}', f"{name_file}.png")

	def screenshot(self, name_file, prefix):
		try:
			self._driver.save_screenshot(self.get_path_photo(name_file, prefix))
		except:
			raise Exception("Can't screenshot")

	def is_element_display(self, element):
		return self.check_element.is_element_visible(element)

	@staticmethod
	def check_locator_type(locator_type):
		try:
			BaseSelenium.normalize_locator_type(locator_type)
			return True
		except (ValueError, AttributeError):
			return False

	def setup_time_implicitly_wait(self, s):
		self._driver.implicitly_wait(s)

	@staticmethod
	def sleep(sec):
		time.sleep(sec)
