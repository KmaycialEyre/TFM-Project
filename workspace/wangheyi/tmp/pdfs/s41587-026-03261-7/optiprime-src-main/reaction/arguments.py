from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
from random import getrandbits
import sys

from jax.random import PRNGKey

from .rx_graph import RxGraph, read_rxfile
from .utils import dt_str, configure_logger


@dataclass
class _RatePretrainArgs(object):
    graph_path: Path
    rx_graph: RxGraph
    data_path: Path
    out_path: Path
    val_split: int
    rng_key: PRNGKey
    num_epochs: int
    batch_size: int
    lr: float
    lr_decay: float
    l1_decay: float
    l2_decay: float


def add_rate_pretrain_args(parser: ArgumentParser):
    # Setting up
    group = parser.add_argument_group('rate_pretrain', 'Rate pretraining arguments')
    group.add_argument('graph_rx', type=str,
                       help='RX file describing the reaction network structure')
    group.add_argument('data_dir', type=str,
                       help='Directory containing .CSV files for dataset')
    group.add_argument('--run_dir', '-rd', type=str, default=None,
                       help='Where to store run data and logs. Defaults to ./runs')
    group.add_argument('--val_split', '-val', type=int, default=None,
                       help='Validation split number to use (if manually split)')
    group.add_argument('--seed', '-rng', type=int, default=None,
                       help='Random seed to use')
    # Rate pretraining-specific
    group.add_argument('--num_epochs', '-N', type=int, default=1000,
                       help='Number of epochs to pretrain rates for')
    group.add_argument('--batch_size', '-n', type=int, default=256,
                       help='Batch size to use for pretraining rates')
    group.add_argument('--lr', f'-lr', type=float, default=0.001,
                       help='Learning rate to use for Adam during rate pretraining')
    group.add_argument('--lr_decay', '-eta', type=float, default=1.0,
                       help='Factor by which to decay learning rate during rate pretraining')
    group.add_argument('--l1_decay', '-l1', type=float, default=1e-10,
                       help='Penalty on L1 norm of generator matrix in loss')
    group.add_argument('--l2_decay', '-l2', type=float, default=0.0,
                       help='Penalty on L2 norm of group factors')


def process_rate_pretrain_args(args, name: str) -> _RatePretrainArgs:
    graph_path = Path(args.graph_rx).resolve()
    data_path = Path(args.data_dir).resolve()
    run_path = Path(args.run_dir).resolve() if args.run_dir is not None else Path('./runs')
    out_path = run_path / f'{name}_{dt_str()}'
    out_path.mkdir(parents=True, exist_ok=True)
    (out_path / 'rate_pretrain').mkdir(parents=True, exist_ok=True)
    configure_logger(out_path / 'rate_pretrain')
    rx_graph = read_rxfile(graph_path)
    val_split = args.val_split
    seed = args.seed if args.seed is not None else getrandbits(31)
    rng_key = PRNGKey(seed)
    with (out_path / 'rate_pretrain' / 'metadata.json').open('w+') as f:
        json.dump({'created': dt_str(),
                   'rx_graph': str(graph_path),
                   'data_dir': args.data_dir,
                   'val_split': args.val_split,
                   'seed': seed,
                   'num_epochs': args.num_epochs,
                   'batch_size': args.batch_size,
                   'lr': args.lr,
                   'lr_decay': args.lr_decay,
                   'l1_decay': args.l1_decay,
                   'l2_decay': args.l2_decay}, f)
    return _RatePretrainArgs(graph_path, rx_graph=rx_graph, data_path=data_path, out_path=out_path,
                             val_split=val_split, rng_key=rng_key, num_epochs=args.num_epochs,
                             batch_size=args.batch_size, lr=args.lr, lr_decay=args.lr_decay,
                             l1_decay=args.l1_decay, l2_decay=args.l2_decay)


@dataclass
class _ModelPretrainArgs(object):
    run_path: Path
    out_path: Path
    data_path: Path
    rng_key: PRNGKey
    rx_graph: RxGraph
    val_split: int
    val_rates: bool


def add_model_pretrain_args(parser: ArgumentParser):
    group = parser.add_argument_group('model_pretrain', 'Model pretraining arguments')
    group.add_argument('run_dir', type=str,
                       help='Directory with rate_pretrain directory to pretrain models on')
    group.add_argument('--data_dir', '-dd', type=str, default=None,
                       help='Directory containing .CSV files for dataset. If not specified, uses '
                             'same data dir as rate pretraining run.')
    group.add_argument('--val_split', '-val', type=int, default=None,
                       help='Validation split number to use (if manually split)')
    group.add_argument('--seed', '-rng', type=int, default=None,
                       help='Random seed to use')


def process_model_pretrain_args(args, name: str) -> _ModelPretrainArgs:
    run_path = Path(args.run_dir).resolve()
    with (run_path / 'rate_pretrain' / 'metadata.json').open('r') as f:
        metadata = json.load(f)
    out_path = run_path.parent / f'{name}_{dt_str()}'
    configure_logger(out_path)
    # Use same data dir as rate pretraining run if not specified
    data_path = Path(args.data_dir).resolve() if args.data_dir is not None else \
                Path(metadata['data_dir']).resolve()
    if metadata['val_split'] is not None:
        val_split = metadata['val_split']
        val_rates = False
    else:
        val_split = args.val_split
        val_rates = (val_split is not None)
    rx_graph = read_rxfile(Path(metadata['rx_graph']))
    seed = args.seed if args.seed is not None else getrandbits(31)
    rng_key = PRNGKey(seed)
    return _ModelPretrainArgs(run_path=run_path, out_path=out_path, data_path=data_path,
                              rx_graph=rx_graph, rng_key=rng_key,
                              val_split=val_split, val_rates=val_rates)


@dataclass
class _ModelTrainArgs(object):
    run_path: Path
    out_path: Path
    data_path: Path
    rng_key: PRNGKey
    rx_graph: RxGraph
    val_split: int
    num_epochs: int
    num_warmup: int
    batch_size: int
    lr: float
    lr_decay: float
    l1_decay: float
    l2_decay: float
    init_decay: float


def add_model_train_args(parser: ArgumentParser):
    group = parser.add_argument_group('model_train', 'Model training arguments')
    group.add_argument('--run_dir', '-rd', type=str, default=None,
                       help='Directory with log_rates directory to initialize rates with')
    group.add_argument('--graph_rx', '-rx', type=str, default=None,
                       help='RX file describing the reaction network structure')
    group.add_argument('--data_dir', '-dd', type=str, default=None,
                       help='Directory containing .CSV files for dataset. If not specified, uses '
                            'same data dir as the rate pretraining run')
    group.add_argument('--val_split', '-val', type=int, default=None,
                       help='Validation split number to use (if manually split)')
    group.add_argument('--seed', '-rng', type=int, default=None,
                       help='Random seed to use')
    group.add_argument('--num_epochs', '-N', type=int, default=1000,
                       help='Number of epochs to train models for')
    group.add_argument('--num_warmup', '-nw', type=int, default=25,
                       help='Number of epochs to spend linearly increasing learning rate')
    group.add_argument('--batch_size', '-n', type=int, default=256,
                       help='Batch size to use for training.')
    group.add_argument('--lr', '-lr', type=float, default=0.001,
                       help='Learning rate')
    group.add_argument('--lr_decay', '-eta', type=float, default=1.0,
                       help='Factor to decay lr by each epoch')
    group.add_argument('--l1_decay', '-l1', type=float, default=1e-10,
                       help='Penalty on L1 norm of generator matrix in loss')
    group.add_argument('--l2_decay', '-l2', type=float, default=0,
                       help='L2 decay for weights and rates')
    group.add_argument('--init_decay', '-li', type=float, default=0,
                       help='Decay to init weight')


def process_model_train_args(args) -> _ModelTrainArgs:
    name = Path(sys.argv[0]).stem
    # Process run_path
    run_path = Path(args.run_dir).resolve() if args.run_dir is not None else None
    if run_path is not None and (run_path / 'rate_pretrain').is_dir():
        with (run_path / 'rate_pretrain' / 'metadata.json').open('r') as f:
            metadata = json.load(f)
    else:
        metadata = None
    # Set output dir
    out_path = (run_path.parent / f'{name}_{dt_str()}' if run_path is not None
                else Path(f'runs/{name}_{dt_str()}'))
    configure_logger(out_path)
    # Find data dir
    if args.data_dir is None:
        assert metadata is not None, 'Run path must contain rate_pretrain/metadata.json file ' \
                                     'if --data_dir is not specified'
        data_path = Path(metadata['data_dir']).resolve()
    else:
        data_path = Path(args.data_dir).resolve()
    # Configure reaction graph
    if args.graph_rx is None:
        assert metadata is not None, 'Run path must contain rate_pretrain/metadata.json file ' \
                                     'if --graph_rx is not specified'
        rx_graph = read_rxfile(Path(metadata['rx_graph']))
    else:
        rx_graph = read_rxfile(Path(args.graph_rx))
    # Metadata val_split takes precedence over args.val_split
    if metadata is not None:
        if metadata['val_split'] is not None:
            val_split = metadata['val_split']
        else:
            val_split = args.val_split
    else:
        val_split = args.val_split
    seed = args.seed if args.seed is not None else getrandbits(31)
    rng_key = PRNGKey(seed)
    # TODO: Save metadata
    return _ModelTrainArgs(run_path=run_path, out_path=out_path, data_path=data_path,
                           rng_key=rng_key, rx_graph=rx_graph, val_split=val_split,
                           num_epochs=args.num_epochs, num_warmup=args.num_warmup,
                           batch_size=args.batch_size, lr=args.lr, lr_decay=args.lr_decay,
                           l1_decay=args.l1_decay, l2_decay=args.l2_decay,
                           init_decay=args.init_decay)
