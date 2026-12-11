from glob import glob
from os.path import getmtime, isfile, getsize

from src.drivers.driver_interface import DriverInterface


class DriverLocal(DriverInterface):

    def __init__(self, driver_config):
        super().__init__(driver_config)
        self.dir_path = str(self.driver_config['path'])

    def get_metrics(self):
        files = [f for f in glob(self.dir_path, recursive=True) if isfile(f)]

        if files:
            latest_file = max(files, key=getmtime)
            latest_file_creation_date = getmtime(latest_file)
            latest_filesize = getsize(latest_file)
        else:
            latest_filesize = 0
            latest_file_creation_date = 0

        return {
            "latest_backup_timestamp": latest_file_creation_date,
            "latest_backup_size": latest_filesize,
            "backup_count": len(files),
        }
