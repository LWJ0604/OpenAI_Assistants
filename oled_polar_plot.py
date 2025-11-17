"""
OLED Polar Plot Module
======================
Polar coordinate plotting utilities for OLED device characterization.

Author: T.-W. Yoon (LWJ0604)
Date: 2025-11-17
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.figure import Figure
from typing import Optional, List, Tuple, Dict
import plotly.graph_objects as go
from oled_daq import OLEDMeasurement, lambertian_pattern


class OLEDPolarPlotter:
    """Polar plotting utilities for OLED measurements."""

    def __init__(self, figsize: Tuple[int, int] = (10, 10), dpi: int = 100):
        self.figsize = figsize
        self.dpi = dpi

    def plot_current_polar(
        self,
        measurement: OLEDMeasurement,
        title: str = "OLED Current Distribution (Polar)",
        normalize: bool = True
    ) -> Figure:
        """
        Plot current distribution in polar coordinates.

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        title : str
            Plot title
        normalize : bool
            Normalize to maximum value

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        fig = plt.figure(figsize=self.figsize, dpi=self.dpi)
        ax = fig.add_subplot(111, projection='polar')

        # Create angle array
        n_points = len(measurement.current_density)
        theta = np.linspace(0, 2 * np.pi, n_points, endpoint=False)

        # Get radial values
        r = measurement.current_density

        if normalize and r.max() > 0:
            r = r / r.max()

        # Plot
        ax.plot(theta, r, 'b-', linewidth=2, label='Current Density')
        ax.fill(theta, r, 'b', alpha=0.25)

        # Formatting
        ax.set_title(title, pad=20, fontsize=14, fontweight='bold')
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

        if normalize:
            ax.set_ylabel('Normalized Current Density', labelpad=30)
        else:
            ax.set_ylabel('Current Density (mA/cm²)', labelpad=30)

        plt.tight_layout()
        return fig

    def plot_luminance_polar(
        self,
        measurement: OLEDMeasurement,
        title: str = "OLED Luminance Distribution (Polar)",
        compare_lambertian: bool = True
    ) -> Figure:
        """
        Plot luminance distribution in polar coordinates.

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        title : str
            Plot title
        compare_lambertian : bool
            Overlay ideal Lambertian pattern

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        if measurement.luminance is None:
            raise ValueError("No luminance data available in measurement")

        fig = plt.figure(figsize=self.figsize, dpi=self.dpi)
        ax = fig.add_subplot(111, projection='polar')

        # Create angle array
        n_points = len(measurement.luminance)
        theta = np.linspace(0, 2 * np.pi, n_points, endpoint=False)

        # Get radial values (normalized)
        r = measurement.luminance
        if r.max() > 0:
            r = r / r.max()

        # Plot measured data
        ax.plot(theta, r, 'r-', linewidth=2, label='Measured', zorder=2)
        ax.fill(theta, r, 'r', alpha=0.25, zorder=1)

        # Overlay Lambertian pattern
        if compare_lambertian:
            angles_deg = np.linspace(0, 360, 360)
            lambertian = lambertian_pattern(angles_deg, max_intensity=1.0)
            theta_lamb = np.deg2rad(angles_deg)
            ax.plot(theta_lamb, lambertian, 'k--', linewidth=1.5,
                   label='Ideal Lambertian', alpha=0.7, zorder=3)

        # Formatting
        ax.set_title(title, pad=20, fontsize=14, fontweight='bold')
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        ax.set_ylabel('Normalized Luminance', labelpad=30)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

        plt.tight_layout()
        return fig

    def plot_efficiency_polar(
        self,
        measurement: OLEDMeasurement,
        metric: str = 'efficacy',
        title: Optional[str] = None
    ) -> Figure:
        """
        Plot efficiency metrics in polar coordinates.

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        metric : str
            'efficacy' for cd/A or 'power_efficiency' for lm/W
        title : str
            Plot title (auto-generated if None)

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        if measurement.luminance is None:
            raise ValueError("No luminance data available in measurement")

        fig = plt.figure(figsize=self.figsize, dpi=self.dpi)
        ax = fig.add_subplot(111, projection='polar')

        # Create angle array
        n_points = len(measurement.voltage)
        theta = np.linspace(0, 2 * np.pi, n_points, endpoint=False)

        # Select metric
        if metric == 'efficacy':
            r = measurement.luminous_efficacy
            metric_label = 'Luminous Efficacy (cd/A)'
            color = 'g'
        elif metric == 'power_efficiency':
            r = measurement.power_efficiency
            metric_label = 'Power Efficiency (lm/W)'
            color = 'm'
        else:
            raise ValueError("metric must be 'efficacy' or 'power_efficiency'")

        if title is None:
            title = f"OLED {metric_label} Distribution (Polar)"

        # Remove infinite and NaN values
        r = np.nan_to_num(r, nan=0.0, posinf=0.0, neginf=0.0)

        # Plot
        ax.plot(theta, r, color=color, linewidth=2, label=metric_label)
        ax.fill(theta, r, color=color, alpha=0.25)

        # Formatting
        ax.set_title(title, pad=20, fontsize=14, fontweight='bold')
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        ax.set_ylabel(metric_label, labelpad=30)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

        plt.tight_layout()
        return fig

    def plot_multi_measurement_polar(
        self,
        measurements: List[OLEDMeasurement],
        labels: List[str],
        metric: str = 'current_density',
        title: str = "OLED Multi-Device Comparison (Polar)"
    ) -> Figure:
        """
        Plot multiple measurements for comparison.

        Parameters:
        -----------
        measurements : List[OLEDMeasurement]
            List of measurements
        labels : List[str]
            Labels for each measurement
        metric : str
            Metric to plot ('current_density', 'luminance', 'efficacy')
        title : str
            Plot title

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        fig = plt.figure(figsize=self.figsize, dpi=self.dpi)
        ax = fig.add_subplot(111, projection='polar')

        colors = plt.cm.tab10(np.linspace(0, 1, len(measurements)))

        for i, (meas, label) in enumerate(zip(measurements, labels)):
            n_points = len(meas.voltage)
            theta = np.linspace(0, 2 * np.pi, n_points, endpoint=False)

            # Select metric
            if metric == 'current_density':
                r = meas.current_density
            elif metric == 'luminance':
                if meas.luminance is None:
                    continue
                r = meas.luminance
            elif metric == 'efficacy':
                if meas.luminous_efficacy is None:
                    continue
                r = meas.luminous_efficacy
            else:
                raise ValueError("Invalid metric")

            # Normalize
            if r.max() > 0:
                r = r / r.max()

            # Plot
            ax.plot(theta, r, color=colors[i], linewidth=2, label=label)
            ax.fill(theta, r, color=colors[i], alpha=0.1)

        # Formatting
        ax.set_title(title, pad=20, fontsize=14, fontweight='bold')
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
        ax.set_ylabel(f'Normalized {metric.replace("_", " ").title()}', labelpad=30)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

        plt.tight_layout()
        return fig

    def plot_interactive_polar(
        self,
        measurement: OLEDMeasurement,
        metric: str = 'current_density'
    ) -> go.Figure:
        """
        Create interactive polar plot using Plotly.

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        metric : str
            Metric to plot

        Returns:
        --------
        go.Figure
            Plotly figure
        """
        n_points = len(measurement.voltage)
        theta_deg = np.linspace(0, 360, n_points, endpoint=False)

        # Select metric
        if metric == 'current_density':
            r = measurement.current_density
            title = 'Current Density (mA/cm²)'
        elif metric == 'luminance':
            if measurement.luminance is None:
                raise ValueError("No luminance data")
            r = measurement.luminance
            title = 'Luminance (cd/m²)'
        elif metric == 'efficacy':
            if measurement.luminous_efficacy is None:
                raise ValueError("No efficacy data")
            r = measurement.luminous_efficacy
            title = 'Luminous Efficacy (cd/A)'
        elif metric == 'power_efficiency':
            if measurement.power_efficiency is None:
                raise ValueError("No power efficiency data")
            r = measurement.power_efficiency
            title = 'Power Efficiency (lm/W)'
        else:
            raise ValueError("Invalid metric")

        # Create figure
        fig = go.Figure()

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta_deg,
            mode='lines',
            name=title,
            fill='toself',
            line=dict(color='blue', width=2)
        ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, r.max() * 1.1] if r.max() > 0 else [0, 1]
                ),
                angularaxis=dict(
                    direction='clockwise',
                    rotation=90
                )
            ),
            showlegend=True,
            title=f"OLED {title} Distribution (Polar)"
        )

        return fig

    def plot_iv_characteristic(
        self,
        measurement: OLEDMeasurement,
        log_scale: bool = True,
        title: str = "OLED I-V Characteristic"
    ) -> Figure:
        """
        Plot I-V characteristic curve (Cartesian).

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        log_scale : bool
            Use log scale for current axis
        title : str
            Plot title

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(10, 6), dpi=self.dpi)

        # Plot current vs voltage
        if log_scale:
            # Avoid log(0) by adding small offset
            current_plot = np.maximum(measurement.current, 1e-12)
            ax.semilogy(measurement.voltage, current_plot, 'b-', linewidth=2, marker='o', markersize=4)
            ax.set_ylabel('Current (A) [log scale]', fontsize=12, fontweight='bold')
        else:
            ax.plot(measurement.voltage, measurement.current, 'b-', linewidth=2, marker='o', markersize=4)
            ax.set_ylabel('Current (A)', fontsize=12, fontweight='bold')

        ax.set_xlabel('Voltage (V)', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.grid(True, alpha=0.3)
        ax.set_xlim(measurement.voltage.min(), measurement.voltage.max())

        plt.tight_layout()
        return fig

    def plot_jvl_characteristics(
        self,
        measurement: OLEDMeasurement,
        title: str = "OLED J-V-L Characteristics"
    ) -> Figure:
        """
        Plot Current Density, Voltage, and Luminance characteristics.

        Parameters:
        -----------
        measurement : OLEDMeasurement
            Measurement data
        title : str
            Plot title

        Returns:
        --------
        Figure
            Matplotlib figure
        """
        if measurement.luminance is None:
            raise ValueError("No luminance data available")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=self.dpi)

        # Plot 1: J-V
        ax1.semilogy(measurement.voltage, measurement.current_density, 'b-',
                     linewidth=2, marker='o', markersize=4)
        ax1.set_xlabel('Voltage (V)', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Current Density (mA/cm²) [log]', fontsize=12,
                      fontweight='bold', color='b')
        ax1.tick_params(axis='y', labelcolor='b')
        ax1.grid(True, alpha=0.3)
        ax1.set_title('Current Density vs Voltage', fontsize=12, fontweight='bold')

        # Plot 2: L-V
        ax2_twin = ax2.twinx()

        # Luminance
        ax2.semilogy(measurement.voltage, measurement.luminance, 'r-',
                    linewidth=2, marker='s', markersize=4, label='Luminance')
        ax2.set_xlabel('Voltage (V)', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Luminance (cd/m²) [log]', fontsize=12,
                      fontweight='bold', color='r')
        ax2.tick_params(axis='y', labelcolor='r')

        # Efficacy on twin axis
        ax2_twin.plot(measurement.voltage, measurement.luminous_efficacy, 'g-',
                     linewidth=2, marker='^', markersize=4, label='Efficacy')
        ax2_twin.set_ylabel('Luminous Efficacy (cd/A)', fontsize=12,
                           fontweight='bold', color='g')
        ax2_twin.tick_params(axis='y', labelcolor='g')

        ax2.grid(True, alpha=0.3)
        ax2.set_title('Luminance & Efficacy vs Voltage', fontsize=12, fontweight='bold')

        fig.suptitle(title, fontsize=14, fontweight='bold', y=1.00)
        plt.tight_layout()
        return fig


def create_lambertian_comparison_plot(
    angles_deg: np.ndarray = None,
    figsize: Tuple[int, int] = (10, 10)
) -> Figure:
    """
    Create a reference Lambertian pattern plot.

    Parameters:
    -----------
    angles_deg : np.ndarray
        Angles in degrees (default: 0-360)
    figsize : Tuple[int, int]
        Figure size

    Returns:
    --------
    Figure
        Matplotlib figure
    """
    if angles_deg is None:
        angles_deg = np.linspace(0, 360, 360)

    fig = plt.figure(figsize=figsize, dpi=100)
    ax = fig.add_subplot(111, projection='polar')

    # Generate Lambertian pattern
    intensity = lambertian_pattern(angles_deg)
    theta = np.deg2rad(angles_deg)

    # Plot
    ax.plot(theta, intensity, 'k-', linewidth=2, label='Lambertian Pattern')
    ax.fill(theta, intensity, 'gray', alpha=0.3)

    # Add annotation
    ax.annotate('I(θ) = I₀ × cos(θ)',
               xy=(0, 0.5), xytext=(np.pi/4, 0.7),
               fontsize=12, ha='left',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8),
               arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0.3'))

    # Formatting
    ax.set_title('Ideal Lambertian Emission Pattern', pad=20,
                fontsize=14, fontweight='bold')
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_ylabel('Normalized Intensity', labelpad=30)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

    plt.tight_layout()
    return fig


if __name__ == "__main__":
    # Example usage
    print("OLED Polar Plot Module - Example Usage")
    print("=" * 50)

    from oled_daq import SimulatedDAQ, OLEDCharacterizer

    # Create and run measurement
    daq = SimulatedDAQ()
    characterizer = OLEDCharacterizer(daq)

    measurement = characterizer.iv_sweep(
        v_start=0, v_end=8, v_step=0.2, delay=0.01, device_id="OLED_001"
    )

    # Create plotter
    plotter = OLEDPolarPlotter()

    # Generate plots
    print("\nGenerating polar plots...")

    fig1 = plotter.plot_current_polar(measurement)
    print("✓ Current polar plot created")

    fig2 = plotter.plot_luminance_polar(measurement)
    print("✓ Luminance polar plot created")

    fig3 = plotter.plot_efficiency_polar(measurement, metric='efficacy')
    print("✓ Efficiency polar plot created")

    fig4 = plotter.plot_iv_characteristic(measurement)
    print("✓ I-V characteristic plot created")

    fig5 = plotter.plot_jvl_characteristics(measurement)
    print("✓ J-V-L characteristics plot created")

    fig6 = create_lambertian_comparison_plot()
    print("✓ Lambertian reference plot created")

    print("\nAll plots generated successfully!")
    print("\nNote: Plots are not displayed in this example.")
    print("      Use plt.show() or save with fig.savefig() to view them.")
