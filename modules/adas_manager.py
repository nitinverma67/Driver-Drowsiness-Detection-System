class ADASManager:

    def get_status(
        self,
        speed,
        danger
    ):

        if not danger:
            return "ROAD SAFE"

        if speed > 40:
            return "SEARCHING SAFE STOP"

        if speed > 10:
            return "MOVING TO SAFE POSITION"

        if speed == 0:
            return "VEHICLE SAFELY STOPPED"

        return "EMERGENCY MODE"