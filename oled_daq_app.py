"""
OLED DAQ Streamlit Application
================================
Web-based interface for OLED device characterization and polar plotting.

Author: T.-W. Yoon (LWJ0604)
Date: 2025-11-17

Usage:
    streamlit run oled_daq_app.py
"""

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import io
import json

# Import OLED DAQ modules
from oled_daq import (
    SimulatedDAQ, OLEDCharacterizer, OLEDMeasurement,
    DAQInterface, lambertian_pattern
)
from oled_polar_plot import (
    OLEDPolarPlotter, create_lambertian_comparison_plot
)


# Page configuration
st.set_page_config(
    page_title="OLED DAQ Tool",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)


def init_session_state():
    """Initialize session state variables."""
    if 'measurements' not in st.session_state:
        st.session_state.measurements = []

    if 'daq' not in st.session_state:
        st.session_state.daq = None

    if 'daq_connected' not in st.session_state:
        st.session_state.daq_connected = False

    if 'current_measurement' not in st.session_state:
        st.session_state.current_measurement = None


def sidebar_config():
    """Sidebar configuration and controls."""
    st.sidebar.title("🔬 OLED DAQ Control")

    st.sidebar.markdown("---")

    # DAQ Device Selection
    st.sidebar.subheader("DAQ Device")

    daq_type = st.sidebar.selectbox(
        "Device Type",
        ["Simulated DAQ", "NI-DAQmx", "Serial DAQ"],
        help="Select your DAQ device type"
    )

    # Connection controls
    col1, col2 = st.sidebar.columns(2)

    with col1:
        if st.button("Connect", type="primary", use_container_width=True):
            if daq_type == "Simulated DAQ":
                st.session_state.daq = SimulatedDAQ()
                st.session_state.daq.connect()
                st.session_state.daq_connected = True
                st.success("Connected to Simulated DAQ")
            else:
                st.warning(f"{daq_type} not yet implemented. Using Simulated DAQ.")
                st.session_state.daq = SimulatedDAQ()
                st.session_state.daq.connect()
                st.session_state.daq_connected = True

    with col2:
        if st.button("Disconnect", use_container_width=True):
            if st.session_state.daq is not None:
                st.session_state.daq.disconnect()
                st.session_state.daq_connected = False
                st.info("Disconnected from DAQ")

    # Connection status
    if st.session_state.daq_connected:
        st.sidebar.success("✓ DAQ Connected")
    else:
        st.sidebar.error("✗ DAQ Disconnected")

    st.sidebar.markdown("---")

    # Measurement history
    st.sidebar.subheader("Measurement History")
    st.sidebar.write(f"Total measurements: {len(st.session_state.measurements)}")

    if st.sidebar.button("Clear History", use_container_width=True):
        st.session_state.measurements = []
        st.session_state.current_measurement = None
        st.rerun()

    return daq_type


def measurement_config_tab():
    """Measurement configuration tab."""
    st.header("⚙️ Measurement Configuration")

    if not st.session_state.daq_connected:
        st.warning("⚠️ Please connect to a DAQ device first!")
        return

    # Measurement type selection
    measurement_type = st.selectbox(
        "Measurement Type",
        ["I-V Sweep", "Pulsed Measurement"],
        help="Select the type of measurement to perform"
    )

    st.markdown("---")

    # Device information
    col1, col2 = st.columns(2)

    with col1:
        device_id = st.text_input(
            "Device ID",
            value=f"OLED_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            help="Enter a unique identifier for this device"
        )

    with col2:
        device_area = st.number_input(
            "Device Area (cm²)",
            min_value=0.01,
            max_value=100.0,
            value=1.0,
            step=0.01,
            help="Active area of the OLED device"
        )

    st.markdown("---")

    # Measurement parameters based on type
    if measurement_type == "I-V Sweep":
        st.subheader("I-V Sweep Parameters")

        col1, col2, col3 = st.columns(3)

        with col1:
            v_start = st.number_input(
                "Start Voltage (V)",
                min_value=0.0,
                max_value=20.0,
                value=0.0,
                step=0.1
            )

        with col2:
            v_end = st.number_input(
                "End Voltage (V)",
                min_value=0.0,
                max_value=20.0,
                value=10.0,
                step=0.1
            )

        with col3:
            v_step = st.number_input(
                "Voltage Step (V)",
                min_value=0.01,
                max_value=1.0,
                value=0.1,
                step=0.01
            )

        delay = st.slider(
            "Measurement Delay (s)",
            min_value=0.01,
            max_value=2.0,
            value=0.1,
            step=0.01,
            help="Delay between voltage steps"
        )

        # Calculate number of points
        n_points = int((v_end - v_start) / v_step) + 1
        st.info(f"📊 This sweep will collect {n_points} data points")

        # Run measurement button
        if st.button("🚀 Run I-V Sweep", type="primary", use_container_width=True):
            with st.spinner("Running I-V sweep measurement..."):
                try:
                    characterizer = OLEDCharacterizer(st.session_state.daq)
                    measurement = characterizer.iv_sweep(
                        v_start=v_start,
                        v_end=v_end,
                        v_step=v_step,
                        delay=delay,
                        device_id=device_id
                    )

                    st.session_state.current_measurement = measurement
                    st.session_state.measurements.append(measurement)

                    st.success(f"✅ Measurement completed! Collected {len(measurement.voltage)} data points.")

                except Exception as e:
                    st.error(f"❌ Measurement failed: {str(e)}")

    else:  # Pulsed Measurement
        st.subheader("Pulsed Measurement Parameters")

        col1, col2 = st.columns(2)

        with col1:
            v_pulse = st.number_input(
                "Pulse Voltage (V)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.1
            )

            n_pulses = st.number_input(
                "Number of Pulses",
                min_value=1,
                max_value=100,
                value=10,
                step=1
            )

        with col2:
            pulse_width = st.number_input(
                "Pulse Width (s)",
                min_value=0.01,
                max_value=2.0,
                value=0.1,
                step=0.01
            )

            delay = st.number_input(
                "Delay Between Pulses (s)",
                min_value=0.01,
                max_value=5.0,
                value=0.5,
                step=0.01
            )

        st.info(f"📊 Total measurement time: ~{n_pulses * (pulse_width + delay):.2f} seconds")

        # Run measurement button
        if st.button("🚀 Run Pulsed Measurement", type="primary", use_container_width=True):
            with st.spinner("Running pulsed measurement..."):
                try:
                    characterizer = OLEDCharacterizer(st.session_state.daq)
                    measurement = characterizer.pulsed_measurement(
                        v_pulse=v_pulse,
                        n_pulses=n_pulses,
                        pulse_width=pulse_width,
                        delay=delay,
                        device_id=device_id
                    )

                    st.session_state.current_measurement = measurement
                    st.session_state.measurements.append(measurement)

                    st.success(f"✅ Measurement completed! Collected {len(measurement.voltage)} pulses.")

                except Exception as e:
                    st.error(f"❌ Measurement failed: {str(e)}")


def data_visualization_tab():
    """Data visualization tab."""
    st.header("📊 Data Visualization")

    if st.session_state.current_measurement is None:
        st.info("📭 No measurement data available. Please run a measurement first.")
        return

    measurement = st.session_state.current_measurement

    # Display measurement info
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Device ID", measurement.device_id)

    with col2:
        st.metric("Data Points", len(measurement.voltage))

    with col3:
        st.metric("Timestamp", measurement.timestamp.strftime("%Y-%m-%d %H:%M:%S"))

    st.markdown("---")

    # Data table
    with st.expander("📋 View Data Table", expanded=False):
        df = measurement.to_dataframe()
        st.dataframe(df, use_container_width=True, height=300)

        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"{measurement.device_id}_data.csv",
            mime="text/csv"
        )

    st.markdown("---")

    # Plot type selection
    plot_type = st.selectbox(
        "Select Plot Type",
        [
            "I-V Characteristic",
            "J-V-L Characteristics",
            "Current Density (Polar)",
            "Luminance (Polar)",
            "Luminous Efficacy (Polar)",
            "Power Efficiency (Polar)"
        ]
    )

    plotter = OLEDPolarPlotter(figsize=(10, 10), dpi=100)

    try:
        if plot_type == "I-V Characteristic":
            log_scale = st.checkbox("Use Log Scale", value=True)
            fig = plotter.plot_iv_characteristic(measurement, log_scale=log_scale)

        elif plot_type == "J-V-L Characteristics":
            fig = plotter.plot_jvl_characteristics(measurement)

        elif plot_type == "Current Density (Polar)":
            normalize = st.checkbox("Normalize", value=True)
            fig = plotter.plot_current_polar(measurement, normalize=normalize)

        elif plot_type == "Luminance (Polar)":
            compare_lambertian = st.checkbox("Compare with Lambertian", value=True)
            fig = plotter.plot_luminance_polar(
                measurement,
                compare_lambertian=compare_lambertian
            )

        elif plot_type == "Luminous Efficacy (Polar)":
            fig = plotter.plot_efficiency_polar(measurement, metric='efficacy')

        elif plot_type == "Power Efficiency (Polar)":
            fig = plotter.plot_efficiency_polar(measurement, metric='power_efficiency')

        # Display plot
        st.pyplot(fig)

        # Save button
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=300, bbox_inches='tight')
        buf.seek(0)

        st.download_button(
            label="📥 Download Plot (PNG)",
            data=buf,
            file_name=f"{measurement.device_id}_{plot_type.replace(' ', '_')}.png",
            mime="image/png"
        )

    except ValueError as e:
        st.error(f"❌ Cannot create this plot: {str(e)}")

    except Exception as e:
        st.error(f"❌ Plot generation failed: {str(e)}")


def analysis_tab():
    """Analysis and comparison tab."""
    st.header("🔬 Analysis & Comparison")

    if st.session_state.current_measurement is None:
        st.info("📭 No measurement data available.")
        return

    measurement = st.session_state.current_measurement

    # Key performance metrics
    st.subheader("Key Performance Metrics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        max_current = measurement.current.max()
        st.metric("Max Current", f"{max_current*1000:.3f} mA")

    with col2:
        max_j = measurement.current_density.max()
        st.metric("Max J", f"{max_j:.2f} mA/cm²")

    with col3:
        if measurement.luminance is not None:
            max_lum = measurement.luminance.max()
            st.metric("Max Luminance", f"{max_lum:.1f} cd/m²")
        else:
            st.metric("Max Luminance", "N/A")

    with col4:
        if measurement.luminous_efficacy is not None:
            max_eff = measurement.luminous_efficacy.max()
            st.metric("Max Efficacy", f"{max_eff:.2f} cd/A")
        else:
            st.metric("Max Efficacy", "N/A")

    st.markdown("---")

    # Voltage at specific thresholds
    st.subheader("Operating Voltages")

    col1, col2, col3 = st.columns(3)

    # Find turn-on voltage (current > 1 mA/cm²)
    turn_on_idx = np.where(measurement.current_density > 1.0)[0]
    if len(turn_on_idx) > 0:
        v_turn_on = measurement.voltage[turn_on_idx[0]]
        with col1:
            st.metric("Turn-on Voltage (@ 1 mA/cm²)", f"{v_turn_on:.2f} V")
    else:
        with col1:
            st.metric("Turn-on Voltage", "N/A")

    # Find voltage at specific luminance
    if measurement.luminance is not None:
        lum_100_idx = np.where(measurement.luminance > 100)[0]
        if len(lum_100_idx) > 0:
            v_100 = measurement.voltage[lum_100_idx[0]]
            with col2:
                st.metric("Voltage @ 100 cd/m²", f"{v_100:.2f} V")
        else:
            with col2:
                st.metric("Voltage @ 100 cd/m²", "N/A")

        lum_1000_idx = np.where(measurement.luminance > 1000)[0]
        if len(lum_1000_idx) > 0:
            v_1000 = measurement.voltage[lum_1000_idx[0]]
            with col3:
                st.metric("Voltage @ 1000 cd/m²", f"{v_1000:.2f} V")
        else:
            with col3:
                st.metric("Voltage @ 1000 cd/m²", "N/A")

    st.markdown("---")

    # Lambertian comparison
    if measurement.luminance is not None:
        st.subheader("Lambertian Pattern Analysis")

        fig = create_lambertian_comparison_plot()
        st.pyplot(fig)

        st.info(
            "ℹ️ Ideal OLED devices follow a Lambertian emission pattern where "
            "intensity I(θ) = I₀ × cos(θ). This means the emission is maximum "
            "perpendicular to the surface and decreases as cos(θ) with viewing angle."
        )


def reference_tab():
    """Reference and documentation tab."""
    st.header("📚 Reference & Documentation")

    st.markdown("""
    ## OLED DAQ Tool - User Guide

    ### Overview
    This tool provides comprehensive electrical characterization of OLED (Organic Light-Emitting Diode)
    devices using data acquisition (DAQ) systems with advanced polar coordinate visualization.

    ---

    ### Features

    #### 1. **Measurement Capabilities**
    - **I-V Sweep**: Continuous voltage sweep to measure current-voltage characteristics
    - **Pulsed Measurement**: Pulsed voltage application for degradation studies

    #### 2. **Calculated Parameters**
    - **Current Density (J)**: mA/cm² - normalized current by device area
    - **Power Density**: mW/cm² - electrical power per unit area
    - **Luminance (L)**: cd/m² - brightness measurement
    - **Luminous Efficacy**: cd/A - current efficiency
    - **Power Efficiency**: lm/W - overall power efficiency

    #### 3. **Visualization**
    - **Cartesian Plots**: I-V curves, J-V-L characteristics
    - **Polar Plots**: Angular distribution visualization
    - **Lambertian Comparison**: Compare with ideal emission pattern

    ---

    ### Key Concepts

    #### OLED I-V Characteristics
    OLED devices exhibit diode-like I-V behavior:
    1. **Turn-on voltage**: Voltage where current starts to increase rapidly
    2. **Exponential region**: Current increases exponentially with voltage
    3. **Series resistance**: Limits current at high voltages

    #### Lambertian Emission
    Ideal OLEDs follow Lambertian emission pattern:
    - Intensity: **I(θ) = I₀ × cos(θ)**
    - Maximum emission perpendicular to surface (θ = 0°)
    - Intensity decreases with viewing angle

    #### Key Performance Metrics
    - **Luminous Efficacy (cd/A)**: Light output per unit current
    - **Power Efficiency (lm/W)**: Overall efficiency including voltage
    - **Turn-on Voltage**: Lower is better for power consumption
    - **Maximum Luminance**: Peak brightness capability

    ---

    ### Measurement Best Practices

    1. **Device Preparation**
       - Ensure clean electrical contacts
       - Record device area accurately
       - Allow device to stabilize before measurement

    2. **I-V Sweep Settings**
       - Use appropriate voltage range (typically 0-10V)
       - Smaller steps give better resolution but take longer
       - Add delay for device stabilization

    3. **Data Quality**
       - Check for noise or unstable readings
       - Repeat measurements for consistency
       - Monitor for device degradation

    ---

    ### DAQ Device Support

    #### Currently Supported
    - ✅ Simulated DAQ (for testing and demonstration)

    #### Planned Support
    - 🔄 National Instruments (NI-DAQmx)
    - 🔄 Serial/USB-based DAQ devices
    - 🔄 Custom DAQ interfaces

    ---

    ### Troubleshooting

    | Issue | Solution |
    |-------|----------|
    | No data collected | Check DAQ connection and voltage range |
    | Negative current | Check polarity of connections |
    | No luminance data | Ensure photodetector is connected and calibrated |
    | Noisy data | Increase measurement delay, check grounding |

    ---

    ### References

    1. **OLED Fundamentals**: Organic light-emitting diodes operate on electroluminescence
       principles where electrical current causes organic materials to emit light.

    2. **Characterization Standards**: Follow IEC and CIE standards for OLED measurements.

    3. **Lambertian Emission**: Named after Johann Heinrich Lambert, describes ideal
       diffuse reflection/emission.

    ---

    ### Contact & Support

    **Author**: T.-W. Yoon (LWJ0604)
    **Date**: 2025-11-17
    **License**: MIT License

    For issues or contributions, please visit the project repository.
    """)


def main():
    """Main application function."""
    # Initialize session state
    init_session_state()

    # Title and header
    st.title("🔬 OLED DAQ Tool")
    st.markdown("**Data Acquisition and Polar Plotting for OLED Device Characterization**")

    # Sidebar configuration
    daq_type = sidebar_config()

    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "⚙️ Measurement",
        "📊 Visualization",
        "🔬 Analysis",
        "📚 Reference"
    ])

    with tab1:
        measurement_config_tab()

    with tab2:
        data_visualization_tab()

    with tab3:
        analysis_tab()

    with tab4:
        reference_tab()

    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: gray;'>"
        "OLED DAQ Tool v1.0 | © 2025 T.-W. Yoon | MIT License"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
