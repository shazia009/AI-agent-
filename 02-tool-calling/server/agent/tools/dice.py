from random import randint

from pydantic import BaseModel, Field

from agent.tools.tool import Tool


class DiceArgs(BaseModel):
    sides: int = Field(gt=0, description="The number of sides on the die.")


def roll_dice(args: DiceArgs) -> str:
    return str(randint(1, args.sides))


dice_tool = Tool(
    name="roll_dice",
    description="Roll a die with the requested number of sides and return its random result. Use this for dice-roll requests.",
    args=DiceArgs,
    execute=roll_dice,
)
