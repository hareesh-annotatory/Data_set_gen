import typer, os
from neurova_factory.pipeline.micro_pipeline import run_micro_pipeline
from neurova_factory.bench.run_bench import run as run_bench
from neurova_factory.generator.auto_micro import run_auto_micro

app = typer.Typer()

@app.command()
def micro_run():
    """Run micro pipeline: raw -> canonical -> train/eval -> manifest -> latest pointers."""
    rep = run_micro_pipeline("raw/micro", "data/runs")
    typer.echo(rep)

@app.command()
def micro_bench():
    """Run bench on latest canonical."""
    rep = run_bench("data/canonical/micro/micro_canonical_dedup.jsonl", "data/benchmarks/micro_bench.json")
    typer.echo(rep)

@app.command()
def auto_micro():
    """Generate micro data automatically (OpenAI+Gemini) into raw/auto."""
    rep = run_auto_micro("data/raw/micro/auto")
    typer.echo(rep)

if __name__ == "__main__":
    app()
