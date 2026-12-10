import time
from codecarbon import OfflineEmissionsTracker

t = OfflineEmissionsTracker(country_iso_code="DEU", measure_power_secs=1, save_to_file=False)
t.start()
time.sleep(5)
t.stop()
print(t.final_emissions_data.energy_consumed, "kWh")