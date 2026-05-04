from dataclasses import dataclass

@dataclass
class VersionRecord:
    version: str
    publish_time: str  
    size: int
    maintainers: list

    def to_dict(self):
        return {
            "version": self.version,
            "publish_time": self.publish_time,
            "size": self.size,
            "maintainers": self.maintainers
        }
    

