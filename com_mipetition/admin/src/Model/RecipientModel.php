<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\Model;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\Model\AdminModel;

/**
 * Model for a single recipient.
 */
class RecipientModel extends AdminModel
{
    /**
     * Method to get the table.
     *
     * @param   string  $type    Table type name.
     * @param   string  $prefix  Class prefix.
     * @param   array   $config  Configuration array.
     *
     * @return \Joomla\CMS\Table\Table
     */
    public function getTable($type = 'Recipient', $prefix = 'Joomla\\Component\\Mipetition\\Administrator\\Table\\', $config = [])
    {
        return parent::getTable($type, $prefix, $config);
    }

    /**
     * Method to get the form.
     *
     * @param   array    $data      Data for the form.
     * @param   boolean  $loadData  True if the form is to load its own data, false if not.
     *
     * @return \Joomla\CMS\Form\Form|boolean
     */
    public function getForm($data = [], $loadData = true)
    {
        $form = $this->loadForm('com_mipetition.recipient', 'recipient', ['control' => 'jform', 'load_data' => $loadData]);

        if (empty($form))
        {
            return false;
        }

        return $form;
    }

    /**
     * Method to get the data that should be injected in the form.
     *
     * @return  object
     */
    protected function loadFormData()
    {
        return $this->getItem();
    }
}
