from .flax_model import FlaxRateModel


class ClonedRateModel(FlaxRateModel):
    """
    A cloned version of a FlaxRateModel. Useful for when a rate needs to be repeated with different
    input parameters (e.g., Cas9-binding but with a different PAM or mismatches).
    """
    def __init__(self, flax_model: FlaxRateModel):
        super().__init__(model=flax_model.model, name=f'{flax_model.name}')
