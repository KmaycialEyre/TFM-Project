from typing import Any, Dict

import numpy as np
import pandas as pd
from rs3.seq import predict_seq as rs3_predict

from reaction.rx_input import RxInput, HashedScalarDiskRxInput

from scripts.constants import dNN
from scripts.pe.pe_constants import SCAFFOLDS, PS20_OFFSET
from scripts.pe.pe_inputs import PE_ON_INPUTS, PBS_ON_INPUTS, SYN_INPUTS
from scripts.pe.pe_inputs import RuleSet3Score as OldRS3
from scripts.pe.pe_inputs import NickDinuc as OldDinuc

@RxInput.decorator
class TPERuleSet3Score(HashedScalarDiskRxInput):
    hash_column = 'spacer_hash'

    def process_row(self, row: pd.Series):
        tracr_name = 'Hsu2013' if SCAFFOLDS[row['scaffold_name']][4] == 'U' else 'Chen2013'
        return rs3_predict([row['proto30']], sequence_tracr=tracr_name)

@RxInput.decorator
class TPENickDinuc(RxInput):
    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        values = np.zeros((len(df), 16), dtype=np.float32)
        idxs = df['proto30'].apply(lambda x: dNN.index(x[PS20_OFFSET + 16:PS20_OFFSET + 18]))
        values[np.arange(len(df)), idxs.values] = 1
        cache[self.name] = values


U_PE_ON_INPUTS = PE_ON_INPUTS.copy()
U_PE_ON_INPUTS[U_PE_ON_INPUTS.index(OldRS3)] = TPERuleSet3Score
PBS_ON_INPUTS = PBS_ON_INPUTS.copy()
PBS_ON_INPUTS[PBS_ON_INPUTS.index(OldDinuc)] = TPENickDinuc
SYN_INPUTS = SYN_INPUTS.copy()
