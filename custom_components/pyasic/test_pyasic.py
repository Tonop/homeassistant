# config/test_pyasic.py
import asyncio
import logging
logging.basicConfig(level=logging.DEBUG)

async def test():
    import pyasic
    pyasic.settings.update("default_whatsminer_rpc_password", "admin")
    miner = await pyasic.get_miner("192.168.1.39")
    print("Miner:", miner)
    if miner:
        data = await miner.get_data()
        print("Data:", data.hashrate, "H/s")

asyncio.run(test())