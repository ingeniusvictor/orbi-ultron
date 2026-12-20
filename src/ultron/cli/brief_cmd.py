"""Connect the local daily brief to Google using read-only OAuth."""

from pathlib import Path

import click


@click.group("brief")
def brief() -> None:
    """Configura o muestra el resumen diario local de ORBI."""


@brief.command("connect")
@click.argument(
    "client_json", type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
def connect(client_json: Path) -> None:
    """Abre el consentimiento de Google con un cliente OAuth de escritorio."""
    from ultron.server import brief_google

    try:
        brief_google.connect(client_json)
    except ImportError as exc:
        raise click.ClickException("Instala el extra channel-gmail de ORBI.") from exc
    except Exception as exc:
        # OAuth HTTP and parser errors can contain account or client details.
        raise click.ClickException(
            "No se guardó la conexión. Revisa el cliente de escritorio, "
            "la cuenta de prueba y los permisos del consentimiento."
        ) from exc
    click.echo("Google conectado con acceso de lectura para el resumen diario.")


@brief.command("show")
def show() -> None:
    """Consulta Gmail y Calendar y muestra el resultado en esta terminal."""
    from ultron.server.daily_brief import summary

    click.echo(summary())
