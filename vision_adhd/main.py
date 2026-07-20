import click
import yaml
import logging
import colorlog


def load_config(config_path):
    with open(config_path) as f:
        return yaml.safe_load(f)


def setup_logging(verbose):
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        "%(log_color)s%(levelname)s:%(message)s"
    ))
    logger = colorlog.getLogger()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)


@click.group()
@click.option('--verbose', is_flag=True, help='Enable debug logging')
@click.option('--config', default='config.yaml', help='Path to config file')
@click.pass_context
def cli(ctx, verbose, config):
    """NeuroGaze — Attention Screening CLI."""
    setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj['cfg'] = load_config(config)


@cli.command()
@click.pass_context
def screen(ctx):
    """Full screening session with webcam."""
    from src.ui.app import NeuroGazeApp
    cfg = ctx.obj['cfg']
    app = NeuroGazeApp(cfg, demo=False)
    app.run()


@cli.command()
@click.option('--adhd', is_flag=True, help='Simulate ADHD-like gaze patterns')
@click.option('--auto', is_flag=True, help='Headless run: no SPACE prompts, auto-export PDF')
@click.pass_context
def demo(ctx, adhd, auto):
    """Demo mode with simulated gaze (no webcam needed)."""
    from src.ui.app import NeuroGazeApp
    cfg = ctx.obj['cfg']
    app = NeuroGazeApp(cfg, demo=True, adhd_mode=adhd, auto=auto)
    app.run()


@cli.command()
@click.argument('data_dir')
@click.option('--output-dir', default='data/models', help='Where to save trained models')
@click.pass_context
def train(ctx, data_dir, output_dir):
    """Train on TDAH dataset."""
    from src.models.train import ModelTrainer
    trainer = ModelTrainer()
    trainer.train(data_dir, output_dir)


@cli.command()
@click.argument('session_file')
@click.pass_context
def analyze(ctx, session_file):
    """Re-analyze a saved session JSON."""
    import json
    from src.features.extractor import FeatureVector
    from src.models.classifier import AttentionClassifier

    cfg = ctx.obj['cfg']

    with open(session_file) as f:
        session_data = json.load(f)

    feats = session_data["features"]
    features = FeatureVector(
        fixation_drift_rms=feats["fixation_drift_rms"],
        gaze_dispersion=feats["gaze_dispersion"],
        inhibitory_error_rate=feats["inhibitory_error_rate"],
        prosaccade_latency_cv=feats["prosaccade_latency_cv"],
        rtv_score=feats["rtv_score"],
        distractor_ratio=feats["distractor_ratio"],
        tracking_error_rms=feats["tracking_error_rms"],
    )

    classifier = AttentionClassifier(cfg)
    risk = classifier.classify(features)

    click.echo(f"\nSession: {session_data.get('session_id', session_file)}")
    click.echo(f"Model used:      {risk.model_used}")
    click.echo(f"Composite score: {risk.composite_score:.1f} / 100")
    click.echo(f"Category:        {risk.category}")
    click.echo(f"Valid features:  {risk.n_valid_features}/7")
    click.echo("\nPer-feature insights:")
    for ins in risk.feature_insights:
        click.echo(f"  - {ins.name}: {ins.value:.3f}  (z={ins.z_score:.2f})  {ins.interpretation}")


if __name__ == "__main__":
    cli()