## 项目说明

<p>  
本项目是由Huatek公司开发的智能硬件（含独立GPU）性能测试软件工具。在开发过程中，Intel公司在硬件测试环境搭建与性能指标制定方面提供了重要支持，并与Huatek共同形成了面向终端用户的智能硬件设备（含独立GPU）便捷性能检测与分析联合技术方案。为促进智能硬件设备（含独立GPU）性能测试技术的共享与协作，本项目现已开源。  
</p>  
<p>  
在功能方面，为模拟真实性能负载，项目内置两大经典AI Agent应用模块：翻译助手和PDF图片助手。通过运行这些智能应用，可驱动本地部署的大语言模型进行内容生成，并在模型推理过程中实时采集独立GPU的运行数据，从而实现显卡性能的监控与分析。  
</p>

# 测试环境

- Ubuntu 2204.5 + kernel 6.8.0-59-generic
- Intel(R) Xeon(R) Silver 4410Y
- RAM 128G以上
- GPU A770(16G) * 4
- python 3.10+, python-venv or Miniforge3 Conda 
- docker

# 模型服务部署
以下模型为本工具测试时使用的模型，若要使用更高版本或其它模型，请参考Intel官方文档进行部署。

## 下载IPEX-LLM的docker镜像

```shell
docker pull intelanalytics/ipex-llm-serving-xpu:0.8.3-b18
```

## QWQ-32B 本地服务（推理模型）

<font color=Red>**请在新窗口执行以下命令**</font>

### 下载模型（ModelScope）

```shell
export CACHE_DIR=[模型保存路径]
export MODEL_SUPPLIER=Qwen
export MODEL_NAME=QwQ-32B
# 设置待下载的模型。若GPU资源有限，可以使用 QWQ-32B AWQ量化版本
# export MODEL_NAME=QwQ-32B-AWQ
export MODEL_ID=$MODEL_SUPPLIER/$MODEL_NAME

## ModelScope下载
modelscope download --model $MODEL_ID --local_dir $CACHE_DIR/$MODEL_NAME
```

### 部署模型服务

```shell
export DOCKER_IMAGE=intelanalytics/ipex-llm-serving-xpu:0.8.3-b18
export CONTAINER_NAME=ipex-llm-qwq32b-container

## 启动容器加载下载过的镜像
sudo docker run -itd \
  --net=host \
  --privileged \
  --device=/dev/dri \
  -v $CACHE_DIR:/llm/models \
  -e no_proxy=localhost,127.0.0.1 \
  -e http_proxy=$HTTP_PROXY \
  -e https_proxy=$HTTPS_PROXY \
  --name=$CONTAINER_NAME \
  --shm-size="16g" \
  --entrypoint /bin/bash \
  $DOCKER_IMAGE

## 等待3秒，确保容器完全启动
sleep 3

## 设置模型运行日志，此日志将生成于 $LOCAL_PATH 对应的目录下
export RUNNING_LOG=/llm/models/"$CONTAINER_NAME"_openai_server.log
export LOAD_IN_LOW_BIT=sym_int4 ## 若运行AWQ版本，则该参数需要设置为 "asym_int4"
export SERVED_MODEL_NAME=qwq-32b
export TENSOR_PARALLEL_SIZE=2 ## 使用GPU的个数
export ZE_AFFINITY_MASK=2,3 ## 指定运行的GPU编号
export MAX_NUM_SEQS=4 ## 最大并行访问数
export MAX_MODEL_LEN=20480
export MAX_NUM_BATCHED_TOKENS=20480


## 启动vllm服务，发布模型接口
sudo docker exec -i "$CONTAINER_NAME" /bin/bash -c "
  echo '[INFO] Setting environment variables...'
  echo 'Will log the running status into \"$RUNNING_LOG\"'
  export MODEL_PATH=/llm/models/\"$MODEL_NAME\"
  export LOAD_IN_LOW_BIT=\"$LOAD_IN_LOW_BIT\"
  export SERVED_MODEL_NAME=\"$SERVED_MODEL_NAME\"
  export TENSOR_PARALLEL_SIZE=$TENSOR_PARALLEL_SIZE
  export ZE_AFFINITY_MASK=$ZE_AFFINITY_MASK
  export MAX_NUM_SEQS=$MAX_NUM_SEQS
  export MAX_MODEL_LEN=$MAX_MODEL_LEN
  export MAX_NUM_BATCHED_TOKENS=$MAX_NUM_BATCHED_TOKENS
  export PORT=18001
  bash start-vllm-service.sh >> $RUNNING_LOG 2>&1
  "
```

## Qwen2.5-VL-7B 本地服务（多模态模型）

<font color=Red>**请在新窗口执行以下命令**</font>

### 下载模型（ModelScope）

```shell
export CACHE_DIR=[模型保存路径]
export MODEL_SUPPLIER=Qwen
export MODEL_NAME=Qwen2.5-VL-7B-Instruct
export MODEL_ID=$MODEL_SUPPLIER/$MODEL_NAME

## ModelScope下载
modelscope download --model $MODEL_ID --local_dir $CACHE_DIR/$MODEL_NAME
```

### 部署模型服务

```shell
export DOCKER_IMAGE=intelanalytics/ipex-llm-serving-xpu:0.8.3-b18
export CONTAINER_NAME=ipex-llm-qwenvl-container

## 启动容器加载下载过的镜像
sudo docker run -itd \
  --net=host \
  --privileged \
  --device=/dev/dri \
  -v $CACHE_DIR:/llm/models \
  -e no_proxy=localhost,127.0.0.1 \
  -e http_proxy=$HTTP_PROXY \
  -e https_proxy=$HTTPS_PROXY \
  --name=$CONTAINER_NAME \
  --shm-size="16g" \
  --entrypoint /bin/bash \
  $DOCKER_IMAGE

## 等待3秒，确保容器完全启动
sleep 3

## 设置模型运行日志，此日志将生成于 $LOCAL_PATH 对应的目录下
export RUNNING_LOG=/llm/models/"$CONTAINER_NAME"_openai_server.log
export LOAD_IN_LOW_BIT=sym_int4 ## 若运行AWQ版本，则该参数需要设置为 "asym_int4"
export SERVED_MODEL_NAME=qwenvl-7b
export TENSOR_PARALLEL_SIZE=2 ## 使用GPU的个数
export ZE_AFFINITY_MASK=2,3 ## 指定运行的GPU编号
export MAX_NUM_SEQS=4 ## 最大并行访问数
export MAX_MODEL_LEN=20480
export MAX_NUM_BATCHED_TOKENS=20480


## 启动vllm服务，发布模型接口
sudo docker exec -i "$CONTAINER_NAME" /bin/bash -c "
  echo '[INFO] Setting environment variables...'
  echo 'Will log the running status into \"$RUNNING_LOG\"'
  export MODEL_PATH=/llm/models/\"$MODEL_NAME\"
  export LOAD_IN_LOW_BIT=\"$LOAD_IN_LOW_BIT\"
  export SERVED_MODEL_NAME=\"$SERVED_MODEL_NAME\"
  export TENSOR_PARALLEL_SIZE=$TENSOR_PARALLEL_SIZE
  export ZE_AFFINITY_MASK=$ZE_AFFINITY_MASK
  export MAX_NUM_SEQS=$MAX_NUM_SEQS
  export MAX_MODEL_LEN=$MAX_MODEL_LEN
  export MAX_NUM_BATCHED_TOKENS=$MAX_NUM_BATCHED_TOKENS
  export PORT=18002
  bash start-vllm-service.sh >> $RUNNING_LOG 2>&1
  "
```

# Testbed发布

为避免python依赖间的版本冲突问题，应使用虚拟环境运行此项目。请参考以下步骤发布此项目。
本项目使用gradio组件托管Web容器，默认访问端口为7860。

## 创建并激活训环境

### 使用python-venv

```shell
export VENV_DIR=[虚拟环境的保存目录]
python -m venv $VENV_DIR/testbed-venv
source $VENV_DIR/testbed-venv/bin/activate
```

### 使用Miniforge

```shell
conda create -n testbed-venv python=3.11 ## 创建
conda env list ## 查看已有虚拟环境
conda activate testbed-venv ## 激活
```

## 安装依赖

```shell
cd /path/agent-testbed ## 进入当前项目根目录
pip install -r ./requirements.txt
## 等待所有依赖安装完成
```

## 运行项目

```shell
python web_ui.py 
```

此时可通过 http://*[ip address]*:7860 访问Testbed UI（其中 ip address 为当前服务器IP地址）

# Testbed功能介绍

## UI

![主页](./static/images/image01.png)
页面使用gradio组件创建，主要分为两部分：

- ChatBox交互区域（左侧）
- Agents性能统计区域（右侧）

## Agents性能统计功能介绍

![Agents性能统计](./static/images/image02.png)
该区域又Agent选项、Agent Config、Tools Config及信息统计四个组件组成

- Agents：内置2个Agent，分别为
  - PDF图片助手：用于导出PDF文件中的图片，同时可以提取图片中的内容
  - 翻译助手：用于对文件内容进行中英文互译
- Agent Config：智能体配置信息，包括智能体所使用的推理模型相关配置，用于智能体运行过程中的任务拆解及执行规划
  <font color=Red>**请在运行样例前更改推理模型相关配置**</font>
- Tools Config：注册在智能体中的任务执行工具相关配置
  <font color=Red>**请在运行样例前更改相关配置，例如工具所使用的大模型配置**</font>
- 统计信息：用于展示智能体运行期的各项性能指标，包括大模型Tokens各项指标，服务器CPU、内存使用以及GPU相关数据

## PDF图片助手样例

该样例介绍使用内置PDF图片助手导出PDF图片信息时，如何收集服务器各项参数指标

- 步骤 1. 
  右上角Agents选择“PDF图片助手”，选择 `Agent Config` 页签，检查配置是否正确。其中`model`的值为 qwq-32b，`model_server`的值应为 http://127.0.0.1:18001/v1。
  ![PDF图片助手样例](./static/images/image05.png)
- 步骤 2. 
  选择`Tools Config`页签，检查配置是否正确。本样例使用Qwen2.5-VL-7B模型OpenAI接口对图片进行识别，因此`model`的值为 qwenvl-7b，`model_server`的值为 http://127.0.0.1:18002/v1。
  ![PDF图片助手样例](./static/images/image06.png)
- 步骤 3. 
  在ChatBox用户交互组件上传PDF文件，并输入类似“导出文件中的图片”的指令，点击提交按钮。此时智能体依据用户指令中，分析实施步骤及制定执行计划，自动调用相应工具进行处理，同时监控服务器各项指标，并显示在“统计信息”区域.
  ![PDF图片助手样例](./static/images/image03.png)
- 步骤 4. 
  点击“生成报告”按钮会将统计信息生成excel文件，点击此文件可以下载。
  ![PDF图片助手样例](./static/images/image04.png)
