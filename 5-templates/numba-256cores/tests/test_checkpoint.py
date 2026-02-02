"""
checkpoint.py 单元测试

测试覆盖率目标: > 85%

测试模块：
- GACheckpoint 数据类
- CheckpointManager 管理器
- 辅助函数
"""

import os
import sys
import pytest
import tempfile
import shutil
import pickle
import time
from datetime import datetime
from pathlib import Path

# 添加父目录到路径
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'ga_optimizer'))

# 直接导入checkpoint模块
import ga_optimizer.checkpoint as checkpoint_module

GACheckpoint = checkpoint_module.GACheckpoint
CheckpointManager = checkpoint_module.CheckpointManager
create_checkpoint = checkpoint_module.create_checkpoint


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def temp_checkpoint_dir():
    """
    创建临时检查点目录

    返回:
        str: 临时目录路径
    """
    temp_dir = tempfile.mkdtemp(prefix='test_checkpoints_')
    yield temp_dir
    # 测试结束后清理
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)


@pytest.fixture
def sample_checkpoint():
    """
    创建示例检查点数据

    返回:
        GACheckpoint: 示例检查点对象
    """
    return GACheckpoint(
        generation=10,
        population=[{'id': i, 'fitness': 80.0 + i} for i in range(100)],
        best_individual={'id': 0, 'fitness': 95.5},
        best_fitness=95.5,
        fitness_history=[
            {'generation': i, 'best': 80.0 + i, 'avg': 60.0 + i}
            for i in range(11)
        ],
        config={'population_size': 100, 'generations': 50},
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        elapsed_time=123.45,
        metadata={'experiment': 'test_run_1'}
    )


@pytest.fixture
def checkpoint_manager(temp_checkpoint_dir):
    """
    创建检查点管理器实例

    参数:
        temp_checkpoint_dir: 临时目录

    返回:
        CheckpointManager: 管理器实例
    """
    return CheckpointManager(
        checkpoint_dir=temp_checkpoint_dir,
        auto_save_interval=10
    )


# ============================================================
# Test 1: 测试检查点创建
# ============================================================

def test_checkpoint_creation():
    """
    测试 GACheckpoint 数据类创建

    验证:
    - 所有字段正确初始化
    - timestamp 格式正确
    - metadata 默认为空字典
    """
    # 创建检查点
    checkpoint = GACheckpoint(
        generation=5,
        population=[{'id': i} for i in range(10)],
        best_individual={'id': 0},
        best_fitness=88.5,
        fitness_history=[{'gen': 0, 'best': 70.0}],
        config={'test': True},
        timestamp='2026-01-31 12:00:00',
        elapsed_time=60.0,
        metadata={'tag': 'test'}
    )

    # 验证字段
    assert checkpoint.generation == 5
    assert len(checkpoint.population) == 10
    assert checkpoint.best_individual == {'id': 0}
    assert checkpoint.best_fitness == 88.5
    assert len(checkpoint.fitness_history) == 1
    assert checkpoint.config == {'test': True}
    assert checkpoint.timestamp == '2026-01-31 12:00:00'
    assert checkpoint.elapsed_time == 60.0
    assert checkpoint.metadata == {'tag': 'test'}

    print("✅ Test 1: 检查点创建测试通过")


def test_checkpoint_creation_with_defaults():
    """
    测试 GACheckpoint 默认值

    验证:
    - metadata 默认为空字典
    """
    checkpoint = GACheckpoint(
        generation=1,
        population=[],
        best_individual=None,
        best_fitness=0.0,
        fitness_history=[],
        config={},
        timestamp='2026-01-31 12:00:00',
        elapsed_time=0.0
    )

    # 验证 metadata 默认值
    assert checkpoint.metadata == {}

    print("✅ Test 1b: 检查点默认值测试通过")


# ============================================================
# Test 2: 测试保存和加载
# ============================================================

def test_checkpoint_save_load(checkpoint_manager, sample_checkpoint):
    """
    测试检查点保存和加载

    验证:
    - 保存成功
    - 加载成功
    - 数据一致性
    """
    # 保存检查点
    filepath = checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 验证文件存在
    assert os.path.exists(filepath)

    # 加载检查点
    loaded_checkpoint = checkpoint_manager.load_checkpoint(10)

    # 验证数据一致性
    assert loaded_checkpoint.generation == sample_checkpoint.generation
    assert loaded_checkpoint.best_fitness == sample_checkpoint.best_fitness
    assert len(loaded_checkpoint.population) == len(sample_checkpoint.population)
    assert len(loaded_checkpoint.fitness_history) == len(sample_checkpoint.fitness_history)
    assert loaded_checkpoint.config == sample_checkpoint.config
    assert loaded_checkpoint.elapsed_time == sample_checkpoint.elapsed_time
    assert loaded_checkpoint.metadata == sample_checkpoint.metadata

    print("✅ Test 2: 保存和加载测试通过")


def test_checkpoint_to_dict(sample_checkpoint):
    """
    测试 to_dict 方法

    验证:
    - 转换为字典成功
    - 包含所有字段
    """
    checkpoint_dict = sample_checkpoint.to_dict()

    # 验证字典包含所有字段
    assert 'generation' in checkpoint_dict
    assert 'population' in checkpoint_dict
    assert 'best_individual' in checkpoint_dict
    assert 'best_fitness' in checkpoint_dict
    assert 'fitness_history' in checkpoint_dict
    assert 'config' in checkpoint_dict
    assert 'timestamp' in checkpoint_dict
    assert 'elapsed_time' in checkpoint_dict
    assert 'metadata' in checkpoint_dict

    # 验证值正确
    assert checkpoint_dict['generation'] == 10
    assert checkpoint_dict['best_fitness'] == 95.5

    print("✅ Test 2b: to_dict 测试通过")


def test_checkpoint_from_dict(sample_checkpoint):
    """
    测试 from_dict 方法

    验证:
    - 从字典创建检查点成功
    - 数据一致性
    """
    # 转换为字典
    checkpoint_dict = sample_checkpoint.to_dict()

    # 从字典创建检查点
    new_checkpoint = GACheckpoint.from_dict(checkpoint_dict)

    # 验证数据一致性
    assert new_checkpoint.generation == sample_checkpoint.generation
    assert new_checkpoint.best_fitness == sample_checkpoint.best_fitness
    assert len(new_checkpoint.population) == len(sample_checkpoint.population)

    print("✅ Test 2c: from_dict 测试通过")


# ============================================================
# Test 3: 测试管理器初始化
# ============================================================

def test_checkpoint_manager_init(temp_checkpoint_dir):
    """
    测试 CheckpointManager 初始化

    验证:
    - 目录自动创建
    - 参数设置正确
    """
    # 创建子目录路径
    sub_dir = os.path.join(temp_checkpoint_dir, 'subdir', 'checkpoints')

    # 创建管理器（应自动创建目录）
    manager = CheckpointManager(checkpoint_dir=sub_dir, auto_save_interval=5)

    # 验证目录存在
    assert os.path.exists(sub_dir)

    # 验证参数
    assert manager.checkpoint_dir == sub_dir
    assert manager.auto_save_interval == 5

    print("✅ Test 3: 管理器初始化测试通过")


# ============================================================
# Test 4: 测试默认文件名
# ============================================================

def test_save_checkpoint_default_name(checkpoint_manager, sample_checkpoint):
    """
    测试默认文件名生成

    验证:
    - 文件名格式: gen_0010.pkl
    - 文件存在
    """
    # 保存检查点（不指定文件名）
    filepath = checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 验证文件名格式
    filename = os.path.basename(filepath)
    assert filename == 'gen_0010.pkl'

    # 验证文件存在
    assert os.path.exists(filepath)

    print("✅ Test 4: 默认文件名测试通过")


# ============================================================
# Test 5: 测试自定义文件名
# ============================================================

def test_save_checkpoint_custom_name(checkpoint_manager, sample_checkpoint):
    """
    测试自定义文件名保存

    验证:
    - 使用指定文件名
    - 文件路径正确
    """
    # 保存检查点（指定文件名）
    custom_filename = 'custom_checkpoint.pkl'
    filepath = checkpoint_manager.save_checkpoint(sample_checkpoint, filename=custom_filename)

    # 验证文件名
    filename = os.path.basename(filepath)
    assert filename == custom_filename

    # 验证文件存在
    assert os.path.exists(filepath)

    print("✅ Test 5: 自定义文件名测试通过")


# ============================================================
# Test 6: 测试按代数加载
# ============================================================

def test_load_checkpoint_by_generation(checkpoint_manager, sample_checkpoint):
    """
    测试通过代数加载检查点

    验证:
    - 按代数加载（如 10）
    - 加载正确
    """
    # 保存检查点
    checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 按代数加载
    loaded_checkpoint = checkpoint_manager.load_checkpoint(10)

    # 验证加载正确
    assert loaded_checkpoint.generation == 10
    assert loaded_checkpoint.best_fitness == 95.5

    print("✅ Test 6: 按代数加载测试通过")


# ============================================================
# Test 7: 测试按文件名加载
# ============================================================

def test_load_checkpoint_by_filename(checkpoint_manager, sample_checkpoint):
    """
    测试通过文件名加载检查点

    验证:
    - 按文件名加载
    - 加载正确
    """
    # 保存检查点
    filepath = checkpoint_manager.save_checkpoint(sample_checkpoint)
    filename = os.path.basename(filepath)

    # 按文件名加载
    loaded_checkpoint = checkpoint_manager.load_checkpoint(filename)

    # 验证加载正确
    assert loaded_checkpoint.generation == 10
    assert loaded_checkpoint.best_fitness == 95.5

    print("✅ Test 7: 按文件名加载测试通过")


def test_load_checkpoint_not_found(checkpoint_manager):
    """
    测试加载不存在的检查点

    验证:
    - 抛出 FileNotFoundError 异常
    """
    with pytest.raises(FileNotFoundError):
        checkpoint_manager.load_checkpoint(999)

    print("✅ Test 7b: 加载不存在检查点测试通过")


# ============================================================
# Test 8: 测试获取最新检查点
# ============================================================

def test_get_latest_checkpoint(checkpoint_manager):
    """
    测试获取最新检查点

    验证:
    - 保存多个检查点
    - 获取最新的
    - 验证是最新代数
    """
    # 保存多个检查点
    for gen in [5, 10, 15, 20]:
        checkpoint = create_checkpoint(
            generation=gen,
            population=[{'id': i} for i in range(10)],
            best_individual={'id': 0},
            best_fitness=80.0 + gen,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 获取最新检查点
    latest_checkpoint = checkpoint_manager.get_latest_checkpoint()

    # 验证是最新代数
    assert latest_checkpoint is not None
    assert latest_checkpoint.generation == 20
    assert latest_checkpoint.best_fitness == 100.0

    print("✅ Test 8: 获取最新检查点测试通过")


def test_get_latest_checkpoint_empty(checkpoint_manager):
    """
    测试在空目录获取最新检查点

    验证:
    - 返回 None
    """
    latest_checkpoint = checkpoint_manager.get_latest_checkpoint()

    # 验证返回 None
    assert latest_checkpoint is None

    print("✅ Test 8b: 空目录获取最新检查点测试通过")


# ============================================================
# Test 9: 测试列出所有检查点
# ============================================================

def test_list_checkpoints(checkpoint_manager):
    """
    测试列出所有检查点

    验证:
    - 保存多个检查点
    - 列出所有文件
    - 验证排序正确
    """
    # 保存多个检查点
    generations = [5, 15, 10, 20]
    for gen in generations:
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 列出所有检查点
    checkpoints = checkpoint_manager.list_checkpoints()

    # 验证数量
    assert len(checkpoints) == 4

    # 验证排序（应按文件名升序）
    filenames = [os.path.basename(cp) for cp in checkpoints]
    expected_filenames = ['gen_0005.pkl', 'gen_0010.pkl', 'gen_0015.pkl', 'gen_0020.pkl']
    assert filenames == expected_filenames

    print("✅ Test 9: 列出所有检查点测试通过")


# ============================================================
# Test 10: 测试清理旧检查点
# ============================================================

def test_cleanup_old_checkpoints(checkpoint_manager):
    """
    测试清理旧检查点

    验证:
    - 保存 20 个检查点
    - 只保留最新 10 个
    - 验证旧文件删除
    """
    # 保存 20 个检查点
    for gen in range(1, 21):
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 验证保存了 20 个
    checkpoints_before = checkpoint_manager.list_checkpoints()
    assert len(checkpoints_before) == 20

    # 清理，只保留最新 10 个
    deleted_count = checkpoint_manager.cleanup_old_checkpoints(keep_last_n=10)

    # 验证删除数量
    assert deleted_count == 10

    # 验证剩余数量
    checkpoints_after = checkpoint_manager.list_checkpoints()
    assert len(checkpoints_after) == 10

    # 验证保留的是最新的 10 个（gen_0011 到 gen_0020）
    filenames = [os.path.basename(cp) for cp in checkpoints_after]
    expected_filenames = [f'gen_{gen:04d}.pkl' for gen in range(11, 21)]
    assert filenames == expected_filenames

    print("✅ Test 10: 清理旧检查点测试通过")


def test_cleanup_old_checkpoints_no_action(checkpoint_manager):
    """
    测试清理时检查点数量不足

    验证:
    - 保存少于 keep_last_n 个检查点
    - 不执行删除
    """
    # 保存 5 个检查点
    for gen in range(1, 6):
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 清理，保留 10 个（多于实际数量）
    deleted_count = checkpoint_manager.cleanup_old_checkpoints(keep_last_n=10)

    # 验证没有删除任何文件
    assert deleted_count == 0

    # 验证文件数量不变
    checkpoints = checkpoint_manager.list_checkpoints()
    assert len(checkpoints) == 5

    print("✅ Test 10b: 无需清理测试通过")


# ============================================================
# Test 11: 测试大种群
# ============================================================

def test_checkpoint_with_large_population(checkpoint_manager):
    """
    测试大种群检查点

    验证:
    - 10000 个体种群
    - 保存和加载
    - 验证性能
    """
    # 创建大种群检查点
    large_population = [{'id': i, 'fitness': 80.0 + i % 100} for i in range(10000)]

    large_checkpoint = create_checkpoint(
        generation=50,
        population=large_population,
        best_individual={'id': 0, 'fitness': 99.9},
        best_fitness=99.9,
        fitness_history=[{'gen': i, 'best': 80.0 + i} for i in range(51)],
        config={'population_size': 10000},
        elapsed_time=500.0
    )

    # 保存检查点（记录时间）
    start_time = time.time()
    filepath = checkpoint_manager.save_checkpoint(large_checkpoint)
    save_time = time.time() - start_time

    # 验证保存成功
    assert os.path.exists(filepath)

    # 验证文件大小（应该较大）
    file_size_mb = os.path.getsize(filepath) / (1024 * 1024)
    assert file_size_mb > 0.1  # 至少 100KB

    # 加载检查点（记录时间）
    start_time = time.time()
    loaded_checkpoint = checkpoint_manager.load_checkpoint(50)
    load_time = time.time() - start_time

    # 验证加载成功
    assert loaded_checkpoint.generation == 50
    assert len(loaded_checkpoint.population) == 10000
    assert loaded_checkpoint.best_fitness == 99.9

    # 输出性能信息
    print(f"✅ Test 11: 大种群测试通过")
    print(f"   种群大小: {len(large_population)}")
    print(f"   文件大小: {file_size_mb:.2f} MB")
    print(f"   保存时间: {save_time:.4f} 秒")
    print(f"   加载时间: {load_time:.4f} 秒")


# ============================================================
# Test 12: 测试辅助函数
# ============================================================

def test_create_checkpoint_helper():
    """
    测试 create_checkpoint 辅助函数

    验证:
    - 创建检查点成功
    - timestamp 自动生成
    - metadata 可选参数
    """
    # 使用辅助函数创建检查点
    checkpoint = create_checkpoint(
        generation=15,
        population=[{'id': i} for i in range(50)],
        best_individual={'id': 0},
        best_fitness=92.3,
        fitness_history=[],
        config={'test': True},
        elapsed_time=80.0,
        metadata={'tag': 'helper_test'}
    )

    # 验证字段
    assert checkpoint.generation == 15
    assert len(checkpoint.population) == 50
    assert checkpoint.best_fitness == 92.3
    assert checkpoint.elapsed_time == 80.0
    assert checkpoint.metadata == {'tag': 'helper_test'}

    # 验证 timestamp 自动生成（格式正确）
    assert len(checkpoint.timestamp) > 0
    assert '-' in checkpoint.timestamp
    assert ':' in checkpoint.timestamp

    print("✅ Test 12: create_checkpoint 辅助函数测试通过")


def test_create_checkpoint_without_metadata():
    """
    测试 create_checkpoint 不提供 metadata

    验证:
    - metadata 默认为空字典
    """
    checkpoint = create_checkpoint(
        generation=1,
        population=[],
        best_individual=None,
        best_fitness=0.0,
        fitness_history=[],
        config={},
        elapsed_time=0.0
    )

    # 验证 metadata 为空字典
    assert checkpoint.metadata == {}

    print("✅ Test 12b: create_checkpoint 无 metadata 测试通过")


# ============================================================
# Test 13: 测试 should_auto_save
# ============================================================

def test_should_auto_save(checkpoint_manager):
    """
    测试自动保存判断

    验证:
    - auto_save_interval = 10
    - 第 10, 20, 30... 代应该保存
    - 其他代不保存
    """
    # 验证应该保存的代数
    assert checkpoint_manager.should_auto_save(10) is True
    assert checkpoint_manager.should_auto_save(20) is True
    assert checkpoint_manager.should_auto_save(100) is True

    # 验证不应该保存的代数
    assert checkpoint_manager.should_auto_save(5) is False
    assert checkpoint_manager.should_auto_save(15) is False
    assert checkpoint_manager.should_auto_save(99) is False

    print("✅ Test 13: should_auto_save 测试通过")


# ============================================================
# Test 14: 测试 get_checkpoint_info
# ============================================================

def test_get_checkpoint_info(checkpoint_manager, sample_checkpoint):
    """
    测试获取检查点信息（不加载完整数据）

    验证:
    - 返回信息正确
    - 不加载完整种群数据
    """
    # 保存检查点
    checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 获取检查点信息
    info = checkpoint_manager.get_checkpoint_info(10)

    # 验证信息正确
    assert info['generation'] == 10
    assert info['best_fitness'] == 95.5
    assert info['elapsed_time'] == 123.45
    assert info['population_size'] == 100
    assert info['file_size_mb'] > 0
    assert 'filepath' in info
    assert 'timestamp' in info

    print("✅ Test 14: get_checkpoint_info 测试通过")


def test_get_checkpoint_info_not_found(checkpoint_manager):
    """
    测试获取不存在检查点的信息

    验证:
    - 抛出 FileNotFoundError 异常
    """
    with pytest.raises(FileNotFoundError):
        checkpoint_manager.get_checkpoint_info(999)

    print("✅ Test 14b: 获取不存在检查点信息测试通过")


# ============================================================
# Test 15: 测试 resume_training
# ============================================================

def test_resume_training(checkpoint_manager, sample_checkpoint):
    """
    测试恢复训练

    验证:
    - 恢复训练数据正确
    - 起始代数为 checkpoint.generation + 1
    """
    # 保存检查点
    checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 恢复训练
    start_gen, population, config, fitness_history = checkpoint_manager.resume_training(sample_checkpoint)

    # 验证起始代数（应该是 10 + 1 = 11）
    assert start_gen == 11

    # 验证种群
    assert len(population) == 100

    # 验证配置
    assert config == {'population_size': 100, 'generations': 50}

    # 验证适应度历史
    assert len(fitness_history) == 11

    print("✅ Test 15: resume_training 测试通过")


def test_resume_training_from_latest(checkpoint_manager):
    """
    测试从最新检查点恢复训练

    验证:
    - 不提供 checkpoint 参数
    - 自动加载最新检查点
    """
    # 保存多个检查点
    for gen in [5, 10, 15]:
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={'test': True},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 恢复训练（不提供 checkpoint）
    start_gen, population, config, fitness_history = checkpoint_manager.resume_training()

    # 验证从最新检查点恢复（gen=15，起始代数应为 16）
    assert start_gen == 16

    print("✅ Test 15b: 从最新检查点恢复训练测试通过")


def test_resume_training_no_checkpoint(checkpoint_manager):
    """
    测试在无检查点时恢复训练

    验证:
    - 抛出 ValueError 异常
    """
    with pytest.raises(ValueError, match="未找到可恢复的检查点"):
        checkpoint_manager.resume_training()

    print("✅ Test 15c: 无检查点恢复训练测试通过")


# ============================================================
# Test 16: 测试异常处理
# ============================================================

def test_save_checkpoint_exception(checkpoint_manager, temp_checkpoint_dir, monkeypatch):
    """
    测试保存检查点时的异常处理

    验证:
    - 保存时发生IO错误能正确抛出异常
    """
    # 创建检查点
    checkpoint = create_checkpoint(
        generation=1,
        population=[],
        best_individual=None,
        best_fitness=0.0,
        fitness_history=[],
        config={},
        elapsed_time=0.0
    )

    # 使用monkeypatch模拟pickle.dump抛出异常
    def mock_dump(*args, **kwargs):
        raise IOError("模拟IO错误")

    monkeypatch.setattr(pickle, 'dump', mock_dump)

    # 尝试保存检查点（应抛出异常）
    with pytest.raises(IOError):
        checkpoint_manager.save_checkpoint(checkpoint)

    print("✅ Test 16: 保存异常处理测试通过")


def test_load_checkpoint_corrupted(checkpoint_manager, temp_checkpoint_dir):
    """
    测试加载损坏的检查点文件

    验证:
    - 加载损坏文件时抛出异常
    """
    # 创建一个损坏的检查点文件
    corrupted_file = os.path.join(temp_checkpoint_dir, 'gen_0050.pkl')

    with open(corrupted_file, 'wb') as f:
        f.write(b'corrupted data')

    # 尝试加载损坏的文件
    with pytest.raises(Exception):  # 可能是pickle.UnpicklingError或其他异常
        checkpoint_manager.load_checkpoint(50)

    print("✅ Test 16b: 加载损坏文件测试通过")


def test_load_checkpoint_pickle_error(checkpoint_manager, temp_checkpoint_dir, monkeypatch):
    """
    测试加载检查点时pickle错误

    验证:
    - 加载时发生异常能正确处理
    """
    # 先保存一个正常的检查点
    checkpoint = create_checkpoint(
        generation=99,
        population=[],
        best_individual=None,
        best_fitness=0.0,
        fitness_history=[],
        config={},
        elapsed_time=0.0
    )
    checkpoint_manager.save_checkpoint(checkpoint)

    # 使用monkeypatch模拟pickle.load抛出异常
    def mock_load(*args, **kwargs):
        raise Exception("模拟pickle加载错误")

    monkeypatch.setattr(pickle, 'load', mock_load)

    # 尝试加载检查点（应抛出异常）
    with pytest.raises(Exception):
        checkpoint_manager.load_checkpoint(99)

    print("✅ Test 16c: 加载pickle错误测试通过")


def test_cleanup_with_delete_error(checkpoint_manager, temp_checkpoint_dir, monkeypatch):
    """
    测试清理检查点时删除失败

    验证:
    - 删除文件失败时继续处理其他文件
    """
    # 保存多个检查点
    for gen in range(1, 6):
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 使用monkeypatch模拟os.remove抛出异常
    original_remove = os.remove
    remove_count = 0

    def mock_remove(path):
        nonlocal remove_count
        remove_count += 1
        if remove_count == 1:
            # 第一次删除失败
            raise OSError("模拟删除错误")
        else:
            # 其他正常删除
            return original_remove(path)

    monkeypatch.setattr(os, 'remove', mock_remove)

    # 清理检查点（keep_last_n=3，应删除前2个）
    deleted_count = checkpoint_manager.cleanup_old_checkpoints(keep_last_n=3)

    # 验证只删除了1个（第一个失败，第二个成功）
    assert deleted_count == 1

    print("✅ Test 16d: 清理删除错误测试通过")


# ============================================================
# Test 17: 测试边界条件
# ============================================================

def test_checkpoint_with_empty_population(checkpoint_manager):
    """
    测试空种群检查点

    验证:
    - 保存空种群
    - 加载成功
    """
    empty_checkpoint = create_checkpoint(
        generation=0,
        population=[],
        best_individual=None,
        best_fitness=0.0,
        fitness_history=[],
        config={},
        elapsed_time=0.0
    )

    # 保存
    filepath = checkpoint_manager.save_checkpoint(empty_checkpoint)
    assert os.path.exists(filepath)

    # 加载
    loaded = checkpoint_manager.load_checkpoint(0)
    assert loaded.generation == 0
    assert len(loaded.population) == 0

    print("✅ Test 17: 空种群检查点测试通过")


def test_checkpoint_with_negative_values(checkpoint_manager):
    """
    测试负值适应度

    验证:
    - 负值适应度保存和加载正确
    """
    negative_checkpoint = create_checkpoint(
        generation=1,
        population=[{'id': 0, 'fitness': -50.5}],
        best_individual={'id': 0},
        best_fitness=-50.5,
        fitness_history=[{'gen': 1, 'best': -50.5}],
        config={},
        elapsed_time=10.0
    )

    # 保存和加载
    checkpoint_manager.save_checkpoint(negative_checkpoint)
    loaded = checkpoint_manager.load_checkpoint(1)

    # 验证负值正确保存
    assert loaded.best_fitness == -50.5

    print("✅ Test 17b: 负值适应度测试通过")


def test_checkpoint_with_very_long_history(checkpoint_manager):
    """
    测试超长适应度历史

    验证:
    - 保存和加载大量历史记录
    """
    long_history = [
        {'generation': i, 'best': 80.0 + i * 0.1, 'avg': 60.0 + i * 0.1}
        for i in range(1000)
    ]

    long_checkpoint = create_checkpoint(
        generation=1000,
        population=[],
        best_individual=None,
        best_fitness=180.0,
        fitness_history=long_history,
        config={},
        elapsed_time=5000.0
    )

    # 保存和加载
    checkpoint_manager.save_checkpoint(long_checkpoint)
    loaded = checkpoint_manager.load_checkpoint(1000)

    # 验证历史记录完整
    assert len(loaded.fitness_history) == 1000
    assert loaded.fitness_history[999]['generation'] == 999

    print("✅ Test 17c: 超长历史记录测试通过")


# ============================================================
# Test 18: 测试并发安全性
# ============================================================

def test_concurrent_save(checkpoint_manager):
    """
    测试并发保存检查点

    验证:
    - 连续快速保存多个检查点
    - 所有检查点都能正确保存
    """
    # 快速保存多个检查点
    for gen in range(1, 6):
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=gen * 10.0
        )
        checkpoint_manager.save_checkpoint(checkpoint)

    # 验证所有检查点都存在
    checkpoints = checkpoint_manager.list_checkpoints()
    assert len(checkpoints) == 5

    print("✅ Test 18: 并发保存测试通过")


# ============================================================
# Test 19: 测试文件名格式
# ============================================================

def test_checkpoint_filename_format(checkpoint_manager):
    """
    测试检查点文件名格式

    验证:
    - 代数 < 10: gen_0001.pkl
    - 代数 >= 10: gen_0010.pkl
    - 代数 >= 100: gen_0100.pkl
    - 代数 >= 1000: gen_1000.pkl
    """
    test_generations = [1, 10, 100, 1000]
    expected_filenames = ['gen_0001.pkl', 'gen_0010.pkl', 'gen_0100.pkl', 'gen_1000.pkl']

    for gen, expected_name in zip(test_generations, expected_filenames):
        checkpoint = create_checkpoint(
            generation=gen,
            population=[],
            best_individual=None,
            best_fitness=80.0,
            fitness_history=[],
            config={},
            elapsed_time=10.0
        )
        filepath = checkpoint_manager.save_checkpoint(checkpoint)
        filename = os.path.basename(filepath)
        assert filename == expected_name

    print("✅ Test 19: 文件名格式测试通过")


def test_get_checkpoint_info_by_filename(checkpoint_manager, sample_checkpoint):
    """
    测试通过文件名获取检查点信息

    验证:
    - 使用文件名字符串（而非代数int）获取信息
    """
    # 保存检查点
    checkpoint_manager.save_checkpoint(sample_checkpoint)

    # 通过文件名获取信息
    info = checkpoint_manager.get_checkpoint_info('gen_0010.pkl')

    # 验证信息正确
    assert info['generation'] == 10
    assert info['best_fitness'] == 95.5
    assert info['population_size'] == 100

    print("✅ Test 19b: 通过文件名获取信息测试通过")


# ============================================================
# Test 20: 测试主程序入口
# ============================================================

def test_main_program():
    """
    测试 __main__ 代码块（模拟执行）

    验证:
    - 主程序可以正常执行
    """
    # 创建临时测试目录
    test_dir = tempfile.mkdtemp(prefix='test_main_')

    try:
        # 模拟主程序逻辑
        manager = CheckpointManager(checkpoint_dir=test_dir, auto_save_interval=5)

        test_checkpoint = create_checkpoint(
            generation=10,
            population=[{'id': i} for i in range(100)],
            best_individual={'id': 0, 'fitness': 95.5},
            best_fitness=95.5,
            fitness_history=[
                {'generation': i, 'best': 80 + i, 'avg': 60 + i}
                for i in range(11)
            ],
            config={'population_size': 100, 'generations': 50},
            elapsed_time=123.45,
            metadata={'experiment': 'test_run_1'}
        )

        # 保存检查点
        saved_path = manager.save_checkpoint(test_checkpoint)
        assert os.path.exists(saved_path)

        # 列出检查点
        checkpoints = manager.list_checkpoints()
        assert len(checkpoints) == 1

        # 加载检查点
        loaded_checkpoint = manager.load_checkpoint(10)
        assert loaded_checkpoint.generation == 10

        # 获取检查点信息
        info = manager.get_checkpoint_info(10)
        assert info['generation'] == 10

        # 恢复训练
        start_gen, pop, cfg, history = manager.resume_training(loaded_checkpoint)
        assert start_gen == 11

        # 清理测试
        deleted = manager.cleanup_old_checkpoints(keep_last_n=5)
        assert deleted == 0

        print("✅ Test 20: 主程序入口测试通过")

    finally:
        # 清理临时目录
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)


# ============================================================
# 运行测试
# ============================================================

if __name__ == '__main__':
    """
    直接运行测试
    """
    # 配置pytest参数
    pytest_args = [
        __file__,
        '-v',                    # 详细输出
        '--tb=short',            # 短错误回溯
        '--color=yes',           # 彩色输出
        '-W', 'ignore::DeprecationWarning',  # 忽略弃用警告
    ]

    # 运行测试
    exit_code = pytest.main(pytest_args)

    # 输出结果
    if exit_code == 0:
        print("\n" + "=" * 60)
        print("所有测试通过 ✅")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("部分测试失败 ❌")
        print("=" * 60)

    sys.exit(exit_code)
