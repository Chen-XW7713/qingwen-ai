# 第三方组件与模型

本仓库不包含模型权重。模型由用户设备或本机服务从上游下载。

- 中文检测作者代码：[YuchuanTian/AIGC_text_detector](https://github.com/YuchuanTian/AIGC_text_detector)，上游标注 Apache-2.0。
- 原始中文检测模型：[yuchuantian/AIGC_detector_zhv3](https://huggingface.co/yuchuantian/AIGC_detector_zhv3)，模型页标注 Apache-2.0。
- 第三方 ONNX 量化转换：[krito2025/aigc-detector-zh-onnx](https://huggingface.co/krito2025/aigc-detector-zh-onnx)。该转换不是本项目自行训练的模型；其模型卡未单独明确完整许可信息，使用或重新分发权重前应核对原始模型与转换者要求。
- 改写模型：[onnx-community/Qwen2.5-0.5B-Instruct](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct)，请参阅该模型及其基础模型的许可。
- 浏览器推理：[Hugging Face Transformers.js](https://github.com/huggingface/transformers.js)。
- Python 后台依赖见 requirements-web.txt / requirements.txt，各依赖按其上游许可使用。

上述机构或作者未对本项目提供背书。应用源码的许可与第三方模型、库的许可分别适用。
