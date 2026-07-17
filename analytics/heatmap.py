import plotly.graph_objects as go
from django.conf import settings

from analytics.metrics import frame_to_array


COLORSCALE = [
    [0.0, '#2166ac'],
    [0.33, '#1a9850'],
    [0.66, '#fee08b'],
    [1.0, '#d73027'],
]


def build_heatmap_json(frame_data) -> str:
    frame = frame_to_array(frame_data)
    vmax = settings.PRESSURE_SATURATION

    fig = go.Figure(
        data=go.Heatmap(
            z=frame.tolist(),
            colorscale=COLORSCALE,
            zmin=0,
            zmax=vmax,
            colorbar=dict(
                title='Pressure',
                tickvals=[0, vmax * 0.33, vmax * 0.66, vmax * 0.85, vmax],
                ticktext=['Low', 'Medium', 'High', 'Dangerous', 'Max'],
            ),
        )
    )
    fig.update_layout(
        title='Pressure Heatmap',
        xaxis=dict(title='Column', constrain='domain'),
        yaxis=dict(title='Row', autorange='reversed'),
        margin=dict(l=40, r=40, t=50, b=40),
        height=450,
    )
    return fig.to_json()
