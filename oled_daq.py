"""
OLED DAQ Module
================
Data acquisition and electrical characterization tool for OLED devices.

Author: T.-W. Yoon (LWJ0604)
Date: 2025-11-17
"""

import numpy as np
import pandas as pd
from typing import Tuple, Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime


@dataclass
class OLEDMeasurement:
    """Data class for OLED measurement results."""
    voltage: np.ndarray
    current: np.ndarray
    luminance: Optional[np.ndarray] = None
    timestamp: datetime = None
    device_id: str = ""

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

    @property
    def current_density(self) -> np.ndarray:
        """Calculate current density (mA/cm²)."""
        # Assuming device area, can be parameterized
        device_area = 1.0  # cm²
        return np.abs(self.current * 1000) / device_area  # mA/cm²

    @property
    def power_density(self) -> np.ndarray:
        """Calculate power density (mW/cm²)."""
        device_area = 1.0  # cm²
        return np.abs(self.voltage * self.current * 1000) / device_area  # mW/cm²

    @property
    def luminous_efficacy(self) -> Optional[np.ndarray]:
        """Calculate luminous efficacy (cd/A)."""
        if self.luminance is None:
            return None
        with np.errstate(divide='ignore', invalid='ignore'):
            efficacy = self.luminance / self.current_density
            efficacy[~np.isfinite(efficacy)] = 0
        return efficacy

    @property
    def power_efficiency(self) -> Optional[np.ndarray]:
        """Calculate power efficiency (lm/W)."""
        if self.luminance is None:
            return None
        with np.errstate(divide='ignore', invalid='ignore'):
            efficiency = (self.luminance * np.pi) / self.power_density
            efficiency[~np.isfinite(efficiency)] = 0
        return efficiency

    def to_dataframe(self) -> pd.DataFrame:
        """Convert measurement to pandas DataFrame."""
        data = {
            'Voltage (V)': self.voltage,
            'Current (A)': self.current,
            'Current Density (mA/cm²)': self.current_density,
            'Power Density (mW/cm²)': self.power_density,
        }

        if self.luminance is not None:
            data['Luminance (cd/m²)'] = self.luminance
            data['Luminous Efficacy (cd/A)'] = self.luminous_efficacy
            data['Power Efficiency (lm/W)'] = self.power_efficiency

        return pd.DataFrame(data)


class DAQInterface:
    """Abstract interface for DAQ devices."""

    def __init__(self, device_name: str = ""):
        self.device_name = device_name
        self.is_connected = False

    def connect(self) -> bool:
        """Connect to DAQ device."""
        raise NotImplementedError("Subclass must implement connect()")

    def disconnect(self):
        """Disconnect from DAQ device."""
        raise NotImplementedError("Subclass must implement disconnect()")

    def read_voltage(self) -> float:
        """Read voltage from DAQ."""
        raise NotImplementedError("Subclass must implement read_voltage()")

    def read_current(self) -> float:
        """Read current from DAQ."""
        raise NotImplementedError("Subclass must implement read_current()")

    def set_voltage(self, voltage: float):
        """Set output voltage."""
        raise NotImplementedError("Subclass must implement set_voltage()")


class SimulatedDAQ(DAQInterface):
    """Simulated DAQ for testing purposes."""

    def __init__(self, device_name: str = "Simulated DAQ"):
        super().__init__(device_name)
        self.output_voltage = 0.0

        # OLED simulation parameters
        self.threshold_voltage = 2.5  # V
        self.series_resistance = 100  # Ohm
        self.ideality_factor = 3.5
        self.saturation_current = 1e-9  # A

    def connect(self) -> bool:
        """Connect to simulated DAQ."""
        self.is_connected = True
        print(f"Connected to {self.device_name}")
        return True

    def disconnect(self):
        """Disconnect from simulated DAQ."""
        self.is_connected = False
        print(f"Disconnected from {self.device_name}")

    def read_voltage(self) -> float:
        """Read current output voltage."""
        return self.output_voltage

    def read_current(self) -> float:
        """Simulate current based on OLED diode model."""
        if not self.is_connected:
            raise RuntimeError("DAQ not connected")

        V = self.output_voltage

        # Modified Shockley diode equation for OLED
        if V < self.threshold_voltage:
            current = self.saturation_current * (np.exp(V / (self.ideality_factor * 0.026)) - 1)
        else:
            # Above threshold, exponential increase with series resistance
            V_eff = V - self.threshold_voltage
            current = self.saturation_current * np.exp(V_eff / (self.ideality_factor * 0.026))
            current = current / (1 + current * self.series_resistance / V)

        # Add small noise
        noise = np.random.normal(0, current * 0.01)
        return max(0, current + noise)

    def set_voltage(self, voltage: float):
        """Set output voltage."""
        if not self.is_connected:
            raise RuntimeError("DAQ not connected")
        self.output_voltage = max(0, min(voltage, 10))  # Clamp to 0-10V

    def read_luminance(self) -> float:
        """Simulate luminance based on current."""
        current = self.read_current()

        # Simplified luminance model
        if self.output_voltage < self.threshold_voltage:
            return 0.0

        # Luminance proportional to current with some efficiency roll-off
        base_luminance = current * 5000  # cd/m² per A
        efficiency_factor = 1.0 / (1 + current * 100)  # Roll-off at high current

        luminance = base_luminance * efficiency_factor
        noise = np.random.normal(0, luminance * 0.02)
        return max(0, luminance + noise)


class OLEDCharacterizer:
    """OLED electrical characterization tool."""

    def __init__(self, daq: DAQInterface):
        self.daq = daq

    def iv_sweep(
        self,
        v_start: float = 0.0,
        v_end: float = 10.0,
        v_step: float = 0.1,
        delay: float = 0.1,
        device_id: str = ""
    ) -> OLEDMeasurement:
        """
        Perform I-V sweep measurement.

        Parameters:
        -----------
        v_start : float
            Starting voltage (V)
        v_end : float
            Ending voltage (V)
        v_step : float
            Voltage step size (V)
        delay : float
            Delay between measurements (s)
        device_id : str
            Device identifier

        Returns:
        --------
        OLEDMeasurement
            Measurement results
        """
        if not self.daq.is_connected:
            self.daq.connect()

        voltages = np.arange(v_start, v_end + v_step, v_step)
        currents = []
        luminances = []

        for v in voltages:
            self.daq.set_voltage(v)
            import time
            time.sleep(delay)

            current = self.daq.read_current()
            currents.append(current)

            # Try to read luminance if available
            try:
                if hasattr(self.daq, 'read_luminance'):
                    luminance = self.daq.read_luminance()
                    luminances.append(luminance)
            except:
                pass

        # Reset voltage to 0
        self.daq.set_voltage(0)

        luminances_array = np.array(luminances) if luminances else None

        return OLEDMeasurement(
            voltage=voltages,
            current=np.array(currents),
            luminance=luminances_array,
            device_id=device_id
        )

    def pulsed_measurement(
        self,
        v_pulse: float = 5.0,
        n_pulses: int = 10,
        pulse_width: float = 0.1,
        delay: float = 0.5,
        device_id: str = ""
    ) -> OLEDMeasurement:
        """
        Perform pulsed I-V measurement.

        Parameters:
        -----------
        v_pulse : float
            Pulse voltage (V)
        n_pulses : int
            Number of pulses
        pulse_width : float
            Pulse width (s)
        delay : float
            Delay between pulses (s)
        device_id : str
            Device identifier

        Returns:
        --------
        OLEDMeasurement
            Measurement results
        """
        if not self.daq.is_connected:
            self.daq.connect()

        import time

        voltages = []
        currents = []
        luminances = []

        for i in range(n_pulses):
            # Apply pulse
            self.daq.set_voltage(v_pulse)
            time.sleep(pulse_width / 2)

            current = self.daq.read_current()
            currents.append(current)
            voltages.append(v_pulse)

            # Try to read luminance
            try:
                if hasattr(self.daq, 'read_luminance'):
                    luminance = self.daq.read_luminance()
                    luminances.append(luminance)
            except:
                pass

            time.sleep(pulse_width / 2)

            # Turn off
            self.daq.set_voltage(0)
            time.sleep(delay)

        luminances_array = np.array(luminances) if luminances else None

        return OLEDMeasurement(
            voltage=np.array(voltages),
            current=np.array(currents),
            luminance=luminances_array,
            device_id=device_id
        )


def calculate_angular_distribution(
    measurement: OLEDMeasurement,
    angles: np.ndarray = None
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Calculate angular distribution for polar plotting.

    For OLED devices, this can represent:
    - Current distribution vs angle
    - Luminance distribution vs angle (Lambertian pattern)

    Parameters:
    -----------
    measurement : OLEDMeasurement
        Measurement data
    angles : np.ndarray
        Angles in degrees (0-360)

    Returns:
    --------
    Tuple[np.ndarray, np.ndarray]
        (angles in radians, intensity values)
    """
    if angles is None:
        angles = np.linspace(0, 360, len(measurement.voltage), endpoint=False)

    # Convert to radians
    theta = np.deg2rad(angles)

    # Use current density as radial values
    r = measurement.current_density

    return theta, r


def lambertian_pattern(angles_deg: np.ndarray, max_intensity: float = 1.0) -> np.ndarray:
    """
    Generate Lambertian emission pattern for OLED.

    I(θ) = I₀ × cos(θ)

    Parameters:
    -----------
    angles_deg : np.ndarray
        Angles in degrees
    max_intensity : float
        Maximum intensity (at 0°)

    Returns:
    --------
    np.ndarray
        Intensity values following Lambertian pattern
    """
    angles_rad = np.deg2rad(angles_deg)
    # Lambertian distribution
    intensity = max_intensity * np.abs(np.cos(angles_rad))
    return intensity


if __name__ == "__main__":
    # Example usage
    print("OLED DAQ Module - Example Usage")
    print("=" * 50)

    # Create simulated DAQ
    daq = SimulatedDAQ()
    daq.connect()

    # Create characterizer
    characterizer = OLEDCharacterizer(daq)

    # Perform I-V sweep
    print("\nPerforming I-V sweep...")
    measurement = characterizer.iv_sweep(
        v_start=0,
        v_end=8,
        v_step=0.2,
        delay=0.01,
        device_id="OLED_001"
    )

    # Display results
    print(f"\nMeasurement completed at {measurement.timestamp}")
    print(f"Device ID: {measurement.device_id}")
    print(f"Data points: {len(measurement.voltage)}")

    df = measurement.to_dataframe()
    print("\nFirst 10 data points:")
    print(df.head(10).to_string(index=False))

    # Find maximum values
    max_current_idx = np.argmax(measurement.current)
    print(f"\nMaximum current: {measurement.current[max_current_idx]:.6f} A at {measurement.voltage[max_current_idx]:.2f} V")

    if measurement.luminance is not None:
        max_lum_idx = np.argmax(measurement.luminance)
        print(f"Maximum luminance: {measurement.luminance[max_lum_idx]:.2f} cd/m² at {measurement.voltage[max_lum_idx]:.2f} V")

        max_eff_idx = np.argmax(measurement.luminous_efficacy)
        print(f"Maximum efficacy: {measurement.luminous_efficacy[max_eff_idx]:.2f} cd/A at {measurement.voltage[max_eff_idx]:.2f} V")

    daq.disconnect()
    print("\nExample completed successfully!")
