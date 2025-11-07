/*
 Navicat Premium Data Transfer

 Source Server         : bsod
 Source Server Type    : MySQL
 Source Server Version : 80036
 Source Host           : 81.68.237.33:3306
 Source Schema         : bsod

 Target Server Type    : MySQL
 Target Server Version : 80036
 File Encoding         : 65001

 Date: 19/10/2025 21:04:59
*/

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for entity_analysis
-- ----------------------------
DROP TABLE IF EXISTS `entity_analysis`;
CREATE TABLE `entity_analysis`  (
  `analysis_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '分析逻辑唯一标识',
  `logic` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '分析逻辑描述',
  `input_result` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '输入的命令结果 ID',
  `output_clue` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '输出的诊断线索 ID',
  PRIMARY KEY (`analysis_id`) USING BTREE,
  UNIQUE INDEX `analysis_id`(`analysis_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_bsod
-- ----------------------------
DROP TABLE IF EXISTS `entity_bsod`;
CREATE TABLE `entity_bsod`  (
  `bsod_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT 'id',
  `title` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '问题标题',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '问题描述',
  `bound_modules` json NOT NULL COMMENT '关联的 14 个诊断模块',
  PRIMARY KEY (`bsod_id`) USING BTREE,
  UNIQUE INDEX `bsod_id`(`bsod_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_clue
-- ----------------------------
DROP TABLE IF EXISTS `entity_clue`;
CREATE TABLE `entity_clue`  (
  `clue_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '诊断线索唯一标识',
  `type` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '线索类型',
  `value` json NOT NULL COMMENT '线索具体值',
  `source_module` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '生成线索的模块 ID',
  PRIMARY KEY (`clue_id`) USING BTREE,
  UNIQUE INDEX `clue_id`(`clue_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_command
-- ----------------------------
DROP TABLE IF EXISTS `entity_command`;
CREATE TABLE `entity_command`  (
  `cmd_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '调试命令唯一标识',
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '命令名称',
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '命令内容（反引号包裹特殊字符）',
  `params` json NULL COMMENT '命令参数',
  `module_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '所属模块 ID（明确命令归属）',
  PRIMARY KEY (`cmd_id`) USING BTREE,
  UNIQUE INDEX `cmd_id`(`cmd_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_context
-- ----------------------------
DROP TABLE IF EXISTS `entity_context`;
CREATE TABLE `entity_context`  (
  `ctx_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '执行上下文唯一标识',
  `type` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '上下文类型（如 OS + 硬件）',
  `value` json NOT NULL COMMENT '上下文具体值（JSON 格式）',
  PRIMARY KEY (`ctx_id`) USING BTREE,
  UNIQUE INDEX `ctx_id`(`ctx_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_module
-- ----------------------------
DROP TABLE IF EXISTS `entity_module`;
CREATE TABLE `entity_module`  (
  `module_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '诊断模块唯一标识（L1/L2/L3 分层）',
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '模块名称',
  `level` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '模块层级',
  `context_constraint` json NULL COMMENT '模块执行的上下文约束（OS、硬件等）',
  `output_clues` json NOT NULL COMMENT '模块输出的线索类型',
  PRIMARY KEY (`module_id`) USING BTREE,
  UNIQUE INDEX `module_id`(`module_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_next_step
-- ----------------------------
DROP TABLE IF EXISTS `entity_next_step`;
CREATE TABLE `entity_next_step`  (
  `step_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '流转规则唯一标识',
  `step_type` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '流转类型：\r\n- IN_SCENE：同场景内命令流转\r\n- CROSS_SCENE：跨场景模块跳转',
  `target_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '流转目标 ID（按step_type关联）',
  `conditions` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '流转触发条件（表达式）',
  `priority` int(0) NOT NULL COMMENT '规则优先级（值越小越先匹配）',
  PRIMARY KEY (`step_id`) USING BTREE,
  UNIQUE INDEX `step_id`(`step_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_result
-- ----------------------------
DROP TABLE IF EXISTS `entity_result`;
CREATE TABLE `entity_result`  (
  `result_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '命令输出结果唯一标识',
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '命令输出内容',
  `gen_time` datetime(0) NULL DEFAULT NULL COMMENT '结果生成时间',
  `source_cmd` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '生成结果的命令 ID',
  PRIMARY KEY (`result_id`) USING BTREE,
  UNIQUE INDEX `result_id`(`result_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_root_cause
-- ----------------------------
DROP TABLE IF EXISTS `entity_root_cause`;
CREATE TABLE `entity_root_cause`  (
  `rc_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '根本原因唯一标识',
  `rc_type` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '根本原因类型（驱动问题）',
  `rc_desc` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '根本原因详细描述',
  `related_ana_ids` json NOT NULL COMMENT '关联的分析逻辑 ID',
  `related_clue_ids` json NOT NULL COMMENT '关联的诊断线索 ID',
  `severity` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '原因严重程度',
  PRIMARY KEY (`rc_id`) USING BTREE,
  UNIQUE INDEX `rc_id`(`rc_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_solution
-- ----------------------------
DROP TABLE IF EXISTS `entity_solution`;
CREATE TABLE `entity_solution`  (
  `sol_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '解决方案唯一标识',
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '方案内容',
  `based_on_rc_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '方案依据的根本原因 ID',
  PRIMARY KEY (`sol_id`) USING BTREE,
  UNIQUE INDEX `sol_id`(`sol_id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for entity_types
-- ----------------------------
DROP TABLE IF EXISTS `entity_types`;
CREATE TABLE `entity_types`  (
  `id` int(0) NOT NULL AUTO_INCREMENT,
  `label` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '本体名称\r\n',
  `table_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '查询表名',
  `description` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '描述',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `label`(`label`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for nodes
-- ----------------------------
DROP TABLE IF EXISTS `nodes`;
CREATE TABLE `nodes`  (
  `id` bigint(0) NOT NULL AUTO_INCREMENT,
  `node_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '实体id',
  `label` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '实体标签',
  `properties` json NULL COMMENT '属性',
  `created_at` timestamp(0) NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp(0) NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `ux_nodes_external_id`(`node_id`) USING BTREE,
  INDEX `idx_nodes_label`(`label`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for relation_properties
-- ----------------------------
DROP TABLE IF EXISTS `relation_properties`;
CREATE TABLE `relation_properties`  (
  `relation_id` bigint(0) NOT NULL COMMENT '关系id',
  `prop_key` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '属性Key',
  `prop_value` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '属性Value',
  PRIMARY KEY (`relation_id`, `prop_key`) USING BTREE,
  INDEX `idx_rel_prop_key_value`(`prop_key`(50), `prop_value`(100)) USING BTREE,
  CONSTRAINT `fk_rp_rel` FOREIGN KEY (`relation_id`) REFERENCES `relations` (`id`) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Table structure for relations
-- ----------------------------
DROP TABLE IF EXISTS `relations`;
CREATE TABLE `relations`  (
  `id` bigint(0) NOT NULL AUTO_INCREMENT,
  `type` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '关系类型',
  `from_node` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '来源节点ID',
  `to_node` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '去向节点ID\r\n',
  `directed` tinyint(1) NOT NULL DEFAULT 1 COMMENT '是否有项:1-有向(默认) 0-无向',
  `properties` json NULL COMMENT '属性',
  `created_at` timestamp(0) NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` timestamp(0) NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_rel_from`(`from_node`) USING BTREE,
  INDEX `idx_rel_to`(`to_node`) USING BTREE,
  INDEX `idx_rel_type`(`type`) USING BTREE,
  CONSTRAINT `fk_rel_from` FOREIGN KEY (`from_node`) REFERENCES `nodes` (`node_id`) ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT `fk_rel_to` FOREIGN KEY (`to_node`) REFERENCES `nodes` (`node_id`) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

SET FOREIGN_KEY_CHECKS = 1;
