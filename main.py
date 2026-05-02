import machine
import utime

# 1. Setup ADC pins for Joystick
x_axis = machine.ADC(27)
y_axis = machine.ADC(26)

# 2. Setup Digital Pins (Internal Pull-Ups)
# Joystick internal switch (GP16)
js_click = machine.Pin(16, machine.Pin.IN, machine.Pin.PULL_UP)

# New Game Buttons (GP14 and GP15)
btn_a = machine.Pin(14, machine.Pin.IN, machine.Pin.PULL_UP)
btn_b = machine.Pin(15, machine.Pin.IN, machine.Pin.PULL_UP)

# 3. Setup Onboard LED
led = machine.Pin(25, machine.Pin.OUT) 

while True:
    # Read raw analog and map to 0-100
    x_val = int((x_axis.read_u16() / 65535) * 100)
    y_val = int((y_axis.read_u16() / 65535) * 100)
    
    # Read button states (Logic is inverted: 0 means Pressed)
    sw_state = int(js_click.value() == 0)
    a_state = int(btn_a.value() == 0)
    b_state = int(btn_b.value() == 0)
    
    # Toggle LED to show the Pico is active
#    led.toggle()
    
    # Send data to Serial (Format: X,Y,JS,A,B)
    # Example: 50,51,0,1,0 (Center, A pressed)
    print(f"{x_val},{y_val},{sw_state},{a_state},{b_state}")
    
    utime.sleep(0.05)