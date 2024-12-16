from src.apps.qiwei_simplified import QiweiSimplified


if __name__ == '__main__':
    controller = QiweiSimplified()
    controller.run(data_num=10,
                   train_ratio=0.9,
                   valid_ratio=0.1,
                   test_ratio=0,
                   batch_size=3)
