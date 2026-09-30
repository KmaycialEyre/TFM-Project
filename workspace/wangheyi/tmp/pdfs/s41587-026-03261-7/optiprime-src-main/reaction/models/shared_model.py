from typing import List, Optional

import flax.linen as nn

from .flax_model import FlaxRateModel


class SharedFlaxRateModel(FlaxRateModel):
    jax_apply = True
    _MODVAR_CACHE = {}
    _OUT_CACHE = {}

    def __init__(self, model: nn.Module, rngs: Optional[List[str]] = None,
                 name: str = 'SharedFlaxModel', out_index: int = 0):
        self.out_index = out_index
        super().__init__(model, rngs=rngs, name=name)

    @property
    def model_vars(self):
        return self._MODVAR_CACHE[self.name]

    @model_vars.setter
    def model_vars(self, value):
        if self.out_index == 0:
            self._MODVAR_CACHE[self.name] = value

    def apply(self, *args, **kwargs):
        if self.out_index == 0:
            SharedFlaxRateModel._OUT_CACHE[self.name] = self.model.apply(*args, **kwargs)
        return SharedFlaxRateModel._OUT_CACHE[self.name][self.out_index]
