#!/bin/bash
# Kimi集群任务提交脚本
# 用法：./kimi_submit_task.sh <任务类型> <任务描述>

KIMI_PATH="/home/mingrui/.config/Code/User/globalStorage/moonshot-ai.kimi-code/bin/kimi/kimi"
WORK_DIR="/home/mingrui/cta-skill/cta-quant"

# 任务模板
BUG_FIX_TEMPLATE="
任务：修复{FILE}中的{ISSUE}

上下文：
- 错误日志：{LOG}
- 影响范围：{SCOPE}
- 预期行为：{EXPECTED}

要求：
1. 诊断根本原因
2. 提供修复方案（包含代码）
3. 验证修复效果
4. 生成修复报告

工作目录：${WORK_DIR}
"

OPTIMIZE_TEMPLATE="
任务：优化{MODULE}的{METRIC}

当前状态：
- 性能指标：{CURRENT}
- 瓶颈分析：{BOTTLENECK}

优化目标：
- 目标指标：{TARGET}
- 优先级：{PRIORITY}

要求：
1. 性能分析和profiling
2. 识别优化点
3. 实施优化
4. 对比测试
5. 生成优化报告

工作目录：${WORK_DIR}
"

REFACTOR_TEMPLATE="
任务：重构{TARGET}以提升{GOAL}

重构范围：
- 文件列表：{FILES}
- 重构目标：{OBJECTIVE}

要求：
1. 分析现有代码结构
2. 设计重构方案
3. 实施重构（保持功能不变）
4. 编写单元测试
5. 验证功能一致性

工作目录：${WORK_DIR}
"

# 帮助信息
show_help() {
    cat << EOF
Kimi集群任务提交工具

用法：
  ./kimi_submit_task.sh <任务类型> [选项]

任务类型：
  bug       - Bug修复任务
  optimize  - 性能优化任务
  refactor  - 代码重构任务
  custom    - 自定义任务

示例：
  # Bug修复
  ./kimi_submit_task.sh bug --file train.py --issue "内存泄漏"

  # 性能优化
  ./kimi_submit_task.sh optimize --module "因子计算" --target "5倍加速"

  # 代码重构
  ./kimi_submit_task.sh refactor --target "train_fg00.py" --goal "可维护性"

选项：
  --help    显示此帮助信息
  --status  检查Kimi运行状态
  --list    列出运行中的任务

EOF
}

# 检查Kimi状态
check_kimi_status() {
    echo "检查Kimi运行状态..."
    ps aux | grep -i kimi | grep -v grep

    if [ $? -eq 0 ]; then
        echo "✅ Kimi正在运行"
        return 0
    else
        echo "❌ Kimi未运行"
        echo "启动命令：ssh fg00-server '$KIMI_PATH -y'"
        return 1
    fi
}

# 主函数
main() {
    case "$1" in
        --help|-h)
            show_help
            exit 0
            ;;
        --status)
            check_kimi_status
            exit 0
            ;;
        bug|optimize|refactor|custom)
            echo "准备提交Kimi任务：$1"
            echo ""
            echo "⚠️  此脚本用于生成任务模板"
            echo "⚠️  请手动复制模板并在Kimi TUI中粘贴"
            echo ""
            echo "Kimi访问方式："
            echo "1. ssh fg00-server"
            echo "2. 连接到已运行的kimi会话（PID: 66968/67975/129865）"
            echo "   或启动新会话：$KIMI_PATH -y"
            echo ""

            case "$1" in
                bug)
                    echo "$BUG_FIX_TEMPLATE"
                    ;;
                optimize)
                    echo "$OPTIMIZE_TEMPLATE"
                    ;;
                refactor)
                    echo "$REFACTOR_TEMPLATE"
                    ;;
            esac
            ;;
        *)
            echo "未知命令：$1"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
